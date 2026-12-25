import os, tempfile, unittest
from evernote_enex import import_enex, search_notes
class EvernoteEnexTests(unittest.TestCase):
 def setUp(self):self.directory=tempfile.mkdtemp()
 def test_import_and_search(self):
  xml='<en-export><note><title>Project budget</title><content><![CDATA[<en-note><div>House construction cost</div></en-note>]]></content><guid>note-1</guid><tag>Work</tag></note></en-export>'
  self.assertEqual(import_enex(self.directory,"backup.enex",xml)["imported"],1)
  row=search_notes(self.directory,"construction")["notes"][0]
  self.assertEqual(row["title"],"Project budget");self.assertIn("House construction cost",row["content"]);self.assertEqual(row["tags"],["Work"])
  self.assertEqual(os.stat(os.path.join(self.directory,"evernote_notes.json")).st_mode&0o777,0o600)
 def test_reimport_updates_guid(self):
  xml='<en-export><note><title>One</title><content>First</content><guid>same</guid></note></en-export>'
  import_enex(self.directory,"x.enex",xml);import_enex(self.directory,"x.enex",xml.replace("First","Updated"))
  self.assertEqual(search_notes(self.directory)["total"],1);self.assertEqual(search_notes(self.directory)["notes"][0]["content"],"Updated")
 def test_rejects_bad_input(self):
  for name,content in [("x.txt","<en-export/>"),("x.enex","<broken")]:
   with self.assertRaises(ValueError):import_enex(self.directory,name,content)
  with self.assertRaises(ValueError):search_notes(self.directory,"x"*201)
if __name__=="__main__":unittest.main()
