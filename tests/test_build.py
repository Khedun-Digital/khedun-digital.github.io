import html.parser
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"

class Page(html.parser.HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.refs = set()
        self.ids = []
        self.headings = 0
        self.meta = {}
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.refs.add(attrs[key])
        if "srcset" in attrs:
            self.refs.update(image.strip().split()[0] for image in attrs["srcset"].split(","))
        if tag == "h1":
            self.headings += 1
        if tag == "meta":
            self.meta[attrs.get("property", attrs.get("name"))] = attrs.get("content")

class BuiltSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = os.environ.copy()
        env.pop("SITE_PUBLIC", None)
        subprocess.run([sys.executable, "tools/build.py"], cwd=ROOT, env=env, check=True,
                       capture_output=True, text=True)
        cls.pages = {file: Page(file.read_text()) for file in DIST.rglob("index.html")}

    def test_routes_and_assets(self):
        for file, page in self.pages.items():
            route = file.parent.relative_to(DIST).as_posix().removeprefix(".")
            origin = f"https://preview.test/{route.strip('/')}/".replace("preview.test//", "preview.test/")
            for ref in page.refs:
                with self.subTest(page=route, href=ref):
                    parsed = urlsplit(urljoin(origin, ref))
                    if parsed.netloc != "preview.test":
                        continue
                    dest = DIST / parsed.path.lstrip("/")
                    if dest.is_dir():
                        dest /= "index.html"
                    self.assertTrue(dest.is_file())
                    if parsed.fragment:
                        self.assertIn(parsed.fragment, self.pages[dest].ids)

    def test_metadata_and_page_structure(self):
        for page in self.pages.values():
            self.assertEqual(page.headings, 1)
            self.assertEqual(len(page.ids), len(set(page.ids)))
            self.assertEqual(page.meta["robots"], "noindex,nofollow")
            self.assertTrue(page.meta["description"])
            self.assertTrue(page.meta["og:image"].endswith(".jpg"))

    def test_projects_and_notes(self):
        projects = json.loads((ROOT / "content/projects.json").read_text())
        notes = json.loads((ROOT / "content/notes.json").read_text())
        for project in projects:
            self.assertIn(DIST / "projects" / project["slug"] / "index.html", self.pages)
            self.assertTrue((DIST / "assets" / f'{project["slug"]}.webp').is_file())
        for note in notes:
            expected = note["status"] == "published"
            self.assertEqual((DIST / "notes" / note["slug"] / "index.html").is_file(), expected)
        self.assertFalse((DIST / "content").exists())

    def test_reference_material_excluded(self):
        for file in self.pages:
            rendered = file.read_text().lower()
            self.assertNotIn("madhav", rendered)
            self.assertNotIn('href="#"', rendered)
        self.assertFalse(list(DIST.rglob("*.zip")))

if __name__ == "__main__":
    unittest.main()
