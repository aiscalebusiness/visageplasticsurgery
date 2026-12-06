import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE = Path(__file__).resolve().parents[1] / "site"
MANIFEST = json.loads((SITE / "site-manifest.json").read_text())
KNOWN_MISSING = {urlsplit(item["url"]).path for item in MANIFEST["failures"]}


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.resources = []
        self.forms = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.forms.append(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag in {"img", "script", "source", "audio", "video"}:
            for attr in ("src", "data-src", "poster"):
                if attrs.get(attr):
                    self.resources.append(attrs[attr])
        if tag == "link" and (
            "stylesheet" in attrs.get("rel", "") or attrs.get("as") in {"style", "font"}
        ):
            self.resources.append(attrs["href"])


class SiteTests(unittest.TestCase):
    def test_all_manifest_pages_exist(self):
        self.assertGreater(len(MANIFEST["pages"]), 200)
        for path in MANIFEST["pages"]:
            with self.subTest(path=path):
                self.assertTrue((SITE / path.strip("/") / "index.html").is_file())

    def test_resources_are_local_and_available(self):
        problems = set()
        for page in SITE.rglob("*.html"):
            parser = References()
            parser.feed(page.read_text())
            for value in parser.resources:
                if value.startswith(("data:", "blob:")):
                    continue
                parsed = urlsplit(value)
                if parsed.netloc:
                    problems.add(f"External dependency: {value}")
                elif not (SITE / unquote(parsed.path).lstrip("/")).is_file() and parsed.path not in KNOWN_MISSING:
                    problems.add(f"Missing resource: {parsed.path}")
        self.assertEqual(sorted(problems), [])

    def test_internal_links_resolve_or_are_documented_source_issues(self):
        missing = set()
        for page in SITE.rglob("*.html"):
            parser = References()
            parser.feed(page.read_text())
            for value in parser.links:
                parsed = urlsplit(value)
                self.assertNotIn(
                    parsed.netloc,
                    {"visageplasticsurgery.co.nz", "www.visageplasticsurgery.co.nz"},
                    f"Navigation leaves the rebuild: {value}",
                )
                if parsed.scheme or parsed.netloc or not parsed.path.startswith("/"):
                    continue
                target = SITE / unquote(parsed.path).lstrip("/")
                if not (target.is_file() or (target / "index.html").is_file()) and parsed.path not in KNOWN_MISSING:
                    missing.add(parsed.path)
        self.assertEqual(sorted(missing), [])

    def test_forms_cannot_post_to_the_original_clinic(self):
        count = 0
        for page in SITE.rglob("*.html"):
            parser = References()
            parser.feed(page.read_text())
            for form in parser.forms:
                count += 1
                self.assertEqual(form.get("data-static-form"), "true")
                self.assertEqual(form.get("action"), "#")
                self.assertNotIn("data-token", form)
        self.assertGreater(count, 0)
        runtime = (SITE / "rebuild.js").read_text()
        self.assertIn("event.preventDefault()", runtime)
        self.assertIn("does not send or save submissions", runtime)

    def test_no_live_tracking_or_captured_form_tokens(self):
        for page in SITE.rglob("*.html"):
            text = page.read_text()
            with self.subTest(page=page.relative_to(SITE)):
                self.assertNotIn("googletagmanager.com", text)
                self.assertNotIn("ctPublic", text)
                self.assertNotIn("ct_input_name", text)
                self.assertNotIn("data-token=", text)
                self.assertIsNone(re.search(r'"[^"\n]*nonce[^"\n]*"\s*:\s*"[^"\n]+"', text))

    def test_css_dependencies_are_available_or_documented(self):
        missing = set()
        for css in SITE.rglob("*.css"):
            for _, value in re.findall(r"url\(\s*(['\"]?)(.*?)\1\s*\)", css.read_text(errors="replace")):
                if not value.startswith("/"):
                    continue
                path = unquote(urlsplit(value).path)
                if not (SITE / path.lstrip("/")).is_file() and path not in KNOWN_MISSING:
                    missing.add(path)
        self.assertEqual(sorted(missing), [])


if __name__ == "__main__":
    unittest.main()
