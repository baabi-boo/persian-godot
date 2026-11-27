"""Keep public download links tied to complete, published source-matched assets."""

import copy
import importlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
downloads = importlib.import_module("update_persian_downloads")

COMMIT = "0123456789abcdef0123456789abcdef01234567"
REPOSITORY = "baabi-boo/persian-godot"
VERSION = "4.8-beta"
TAG = f"persian-{VERSION}-{COMMIT[:12]}"
BASE = f"https://github.com/{REPOSITORY}"


def published_release():
    assets = []
    for platform in ("windows-x86_64", "linux-x86_64", "macos-universal"):
        for suffix in (".zip", ".zip.sha256"):
            name = f"godot-persian-{VERSION}-{platform}{suffix}"
            assets.append({
                "name": name,
                "state": "uploaded",
                "size": 100,
                "browser_download_url": f"{BASE}/releases/download/{TAG}/{name}",
            })
    return {
        "draft": False,
        "tag_name": TAG,
        "target_commitish": COMMIT,
        "html_url": f"{BASE}/releases/tag/{TAG}",
        "assets": assets,
    }


class DownloadPublicationTests(unittest.TestCase):
    def test_complete_release_uses_all_actual_archive_and_checksum_urls(self):
        release = published_release()
        section = downloads.download_section(release, REPOSITORY, COMMIT, VERSION)
        for asset in release["assets"]:
            self.assertIn(f"]({asset['browser_download_url']})", section)
        self.assertIn(COMMIT, section)

    def test_unpublished_or_other_source_release_cannot_replace_links(self):
        for key, value in (("draft", True), ("target_commitish", "master"), ("tag_name", "other-release")):
            with self.subTest(key=key):
                release = published_release()
                release[key] = value
                with self.assertRaises(ValueError):
                    downloads.download_section(release, REPOSITORY, COMMIT, VERSION)

    def test_partial_upload_or_wrong_asset_destination_is_rejected(self):
        release = published_release()
        cases = []
        missing = copy.deepcopy(release)
        missing["assets"].pop()
        cases.append(missing)
        for key, value in (("state", "starter"), ("size", 0), ("browser_download_url", "https://example.com/file.zip")):
            changed = copy.deepcopy(release)
            changed["assets"][0][key] = value
            cases.append(changed)
        duplicate = copy.deepcopy(release)
        duplicate["assets"].append(copy.deepcopy(duplicate["assets"][0]))
        cases.append(duplicate)
        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(ValueError):
                    downloads.download_section(case, REPOSITORY, COMMIT, VERSION)

    def test_page_update_preserves_other_text_and_validates_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = f"Before\n{downloads.START}\nOld links\n{downloads.END}\nAfter\n"
            for name in downloads.PAGES:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(original, encoding="utf-8")
            second = root / downloads.PAGES[1]
            second.write_text("Missing markers", encoding="utf-8")
            with self.assertRaises(ValueError):
                downloads.update_pages(root, "New links")
            self.assertEqual((root / downloads.PAGES[0]).read_text(encoding="utf-8"), original)
            second.write_text(original, encoding="utf-8")
            downloads.update_pages(root, "New links")
            for name in downloads.PAGES:
                text = (root / name).read_text(encoding="utf-8")
                self.assertTrue(text.startswith("Before\n"))
                self.assertTrue(text.endswith("\nAfter\n"))
                self.assertIn("New links", text)
                self.assertNotIn("Old links", text)


if __name__ == "__main__":
    unittest.main()
