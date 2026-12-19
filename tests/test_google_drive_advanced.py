import base64
import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

import service_connectors as sc


class GoogleDriveAdvancedTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.mkdtemp()
        sc._write(self.directory, {"service_connectors": {"google_drive": {"access_token": "drive-token"}}})

    def tearDown(self):
        import shutil
        shutil.rmtree(self.directory, ignore_errors=True)

    def test_searches_inside_folder_and_returns_next_page(self):
        response = Mock(status_code=200)
        response.json.return_value = {"files": [{"id": "f1", "name": "notes.txt", "mimeType": "text/plain"}],
                                      "nextPageToken": "next-page"}
        with patch("httpx.get", return_value=response) as get:
            result = sc.list_google_drive_files(self.directory, "notes", "folder_123", "prior-page")
        self.assertTrue(result["success"])
        self.assertEqual(result["files"][0]["id"], "f1")
        self.assertEqual(result["next_page_token"], "next-page")
        params = get.call_args.kwargs["params"]
        self.assertIn("'folder_123' in parents", params["q"])
        self.assertIn("name contains 'notes'", params["q"])
        self.assertEqual(params["pageToken"], "prior-page")
        self.assertEqual(get.call_args.kwargs["headers"]["Authorization"], "Bearer drive-token")

    def test_search_validates_folder_and_query_bounds(self):
        for folder in ("bad/folder", "x" * 201):
            with self.assertRaises(ValueError):
                sc.list_google_drive_files(self.directory, "", folder)
        with self.assertRaises(ValueError):
            sc.list_google_drive_files(self.directory, "x" * 121)

    def test_downloads_binary_file_with_metadata(self):
        metadata = Mock(status_code=200)
        metadata.json.return_value = {"id": "file_1", "name": "notes.txt", "mimeType": "text/plain"}
        binary = Mock(status_code=200)
        binary.content = b"hello drive"
        with patch("httpx.get", side_effect=[metadata, binary]) as get:
            result = sc.download_google_drive_file(self.directory, "file_1")
        self.assertTrue(result["success"])
        self.assertEqual(base64.b64decode(result["content_base64"]), b"hello drive")
        self.assertEqual(result["name"], "notes.txt")
        self.assertEqual(get.call_args_list[1].kwargs["params"], {"alt": "media"})

    def test_exports_google_workspace_files_as_pdf(self):
        metadata = Mock(status_code=200)
        metadata.json.return_value = {"id": "doc_1", "name": "Project notes", "mimeType": "application/vnd.google-apps.document"}
        exported = Mock(status_code=200)
        exported.content = b"%PDF"
        with patch("httpx.get", side_effect=[metadata, exported]) as get:
            result = sc.download_google_drive_file(self.directory, "doc_1")
        self.assertTrue(result["success"])
        self.assertEqual(result["name"], "Project notes.pdf")
        self.assertEqual(result["mime_type"], "application/pdf")
        self.assertEqual(get.call_args_list[1].args[0].endswith("/export"), True)

    def test_download_requires_auth_valid_id_and_enforces_size(self):
        sc._write(self.directory, {"service_connectors": {}})
        with self.assertRaises(RuntimeError):
            sc.download_google_drive_file(self.directory, "file_1")
        sc._write(self.directory, {"service_connectors": {"google_drive": {"access_token": "drive-token"}}})
        with self.assertRaises(ValueError):
            sc.download_google_drive_file(self.directory, "../bad")
        metadata = Mock(status_code=200)
        metadata.json.return_value = {"id": "big", "name": "large.bin", "mimeType": "application/octet-stream"}
        binary = Mock(status_code=200)
        binary.content = b"x" * 8_000_001
        with patch("httpx.get", side_effect=[metadata, binary]):
            result = sc.download_google_drive_file(self.directory, "big")
        self.assertFalse(result["success"])
        self.assertEqual(result["status_code"], 413)

    def test_advanced_routes_forward_query_and_file_id(self):
        handler = Mock()
        handler.path = "/v1/connectors/google_drive/files?query=abc&folder_id=folder_1&page_token=next"
        handler.send_json = Mock()
        with patch.object(sc, "list_google_drive_files", return_value={"success": True, "files": []}) as listing:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        listing.assert_called_once_with(self.directory, "abc", "folder_1", "next")
        handler = Mock()
        handler.path = "/v1/connectors/google_drive/download?file_id=file_1"
        handler.send_json = Mock()
        with patch.object(sc, "download_google_drive_file", return_value={"success": True}) as download:
            self.assertTrue(sc.handle_request(handler, "GET", self.directory))
        download.assert_called_once_with(self.directory, "file_1")


if __name__ == "__main__":
    unittest.main()
