import json
import os
import tempfile
import unittest

from evernote_enex import import_enex, search_notes


def _archive(notes):
    return "<en-export>" + notes + "</en-export>"


def _note(title="Title", body="Content", guid="g1", tags="<tag>Work</tag>", created="20261224T000000Z"):
    guid_xml = "<guid>" + guid + "</guid>" if guid is not None else ""
    return ("<note><title>" + title + "</title><content><![CDATA[<en-note>" + body +
            "</en-note>]]></content>" + guid_xml + "<created>" + created +
            "</created>" + tags + "</note>")


class EvernoteEnexTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.mkdtemp()
        self.index_path = os.path.join(self.directory, "evernote_notes.json")

    def test_import_and_search(self):
        xml = _archive(_note("Project budget", "House construction cost", "note-1"))
        self.assertEqual(import_enex(self.directory, "backup.enex", xml)["imported"], 1)
        row = search_notes(self.directory, "construction")["notes"][0]
        self.assertEqual(row["title"], "Project budget")
        self.assertIn("House construction cost", row["content"])
        self.assertEqual(row["tags"], ["Work"])
        self.assertEqual(os.stat(self.index_path).st_mode & 0o777, 0o600)

    def test_reimport_updates_guid(self):
        import_enex(self.directory, "x.enex", _archive(_note(body="First", guid="same")))
        import_enex(self.directory, "x.enex", _archive(_note(body="Updated", guid="same")))
        self.assertEqual(search_notes(self.directory)["total"], 1)
        self.assertEqual(search_notes(self.directory)["notes"][0]["content"], "Updated")

    def test_rejects_wrong_extension_malformed_xml_and_oversize_archive(self):
        for name, content in [("x.txt", "<en-export/>"), ("x.enex", "<broken")]:
            with self.assertRaises(ValueError):
                import_enex(self.directory, name, content)
        with self.assertRaises(ValueError):
            import_enex(self.directory, "large.enex", "<en-export>" + (" " * (5 * 1024 * 1024)) + "</en-export>")

    def test_rejects_more_than_500_notes_without_truncating(self):
        with self.assertRaisesRegex(ValueError, "500"):
            import_enex(self.directory, "many.enex", _archive(_note(guid="x") * 501))
        self.assertFalse(os.path.exists(self.index_path))

    def test_note_content_is_capped_at_100000_characters(self):
        body = "a" * 100500
        import_enex(self.directory, "long.enex", _archive(_note(body=body)))
        self.assertEqual(len(search_notes(self.directory)["notes"][0]["content"]), 100000)

    def test_corrupt_or_wrong_shape_index_is_preserved(self):
        for raw in ("{broken", '{"not":"a list"}'):
            with open(self.index_path, "w", encoding="utf-8") as stream:
                stream.write(raw)
            with self.assertRaises(RuntimeError):
                import_enex(self.directory, "x.enex", _archive(_note()))
            with open(self.index_path, "r", encoding="utf-8") as stream:
                self.assertEqual(stream.read(), raw)

    def test_invalid_tags_in_index_are_rejected_not_overwritten(self):
        original = json.dumps([{"id": "old", "title": "Old", "tags": "not-a-list"}])
        with open(self.index_path, "w", encoding="utf-8") as stream:
            stream.write(original)
        with self.assertRaises(RuntimeError):
            search_notes(self.directory)
        with self.assertRaises(RuntimeError):
            import_enex(self.directory, "x.enex", _archive(_note()))
        with open(self.index_path, "r", encoding="utf-8") as stream:
            self.assertEqual(stream.read(), original)

    def test_missing_guids_with_different_content_do_not_collide(self):
        import_enex(self.directory, "x.enex", _archive(_note(title="Same", body="First", guid=None) +
                                                        _note(title="Same", body="Second", guid=None)))
        self.assertEqual(search_notes(self.directory)["total"], 2)

    def test_search_limit_and_query_boundaries(self):
        with self.assertRaises(ValueError):
            search_notes(self.directory, "x" * 201)
        for limit in (0, 101, "bad"):
            with self.assertRaises(ValueError):
                search_notes(self.directory, limit=limit)
        import_enex(self.directory, "x.enex", _archive(_note()))
        self.assertEqual(len(search_notes(self.directory, limit=1)["notes"]), 1)

    def test_import_refuses_index_overflow_without_dropping_old_notes(self):
        existing = [{"id": "old-" + str(i), "title": "Old", "content": "kept", "tags": []}
                    for i in range(10000)]
        with open(self.index_path, "w", encoding="utf-8") as stream:
            json.dump(existing, stream)
        with self.assertRaisesRegex(ValueError, "10000"):
            import_enex(self.directory, "x.enex", _archive(_note(guid="new-note")))
        with open(self.index_path, "r", encoding="utf-8") as stream:
            saved = json.load(stream)
        self.assertEqual(len(saved), 10000)
        self.assertEqual(saved[0]["id"], "old-0")
        self.assertEqual(saved[-1]["id"], "old-9999")


if __name__ == "__main__":
    unittest.main()
