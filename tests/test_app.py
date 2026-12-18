import tempfile
import unittest
from pathlib import Path

from app import create_app


class FindItTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "test.sqlite")
        self.upload_path = str(Path(self.temp_dir.name) / "uploads")
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "DATABASE": self.db_path,
            "UPLOAD_FOLDER": self.upload_path,
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_home_lists_demo_communities(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"FindIt Demo School", response.data)
        self.assertIn(b"FindIt Demo Church", response.data)

    def test_community_page_is_scoped(self):
        response = self.client.get("/c/demo-school")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"FindIt Demo School", response.data)

    def test_unknown_community_returns_404(self):
        response = self.client.get("/c/not-a-community")
        self.assertEqual(response.status_code, 404)

    def test_report_form_is_available(self):
        response = self.client.get("/c/demo-school/report")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Create a report", response.data)


if __name__ == "__main__":
    unittest.main()
