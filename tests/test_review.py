import base64, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import review_github as g

REPO = {"name": "app", "fork": False, "description": "x", "license": {"key": "mit"}, "language": "Python",
        "default_branch": "main", "pushed_at": "2026-12-31T00:00:00Z", "homepage": ""}


def commit(email):
    return {"commit": {"author": {"email": email}}}


class Checks(unittest.TestCase):
    def test_links_to_missing_files(self):
        md = "[a](docs/a.md) [b](docs/gone.md) [c](https://x.y/z) [d](#top) [e](docs) <img src=\"logo.png\"> [f](./a%20b.md)"
        self.assertEqual(g.broken_local_links(md, {"docs/a.md", "a b.md"}), ["docs/gone.md", "logo.png"])

    def test_emails_are_counted_and_never_printed(self):
        c = [commit("me@example.com"), commit("1+me@users.noreply.github.com")]
        gaps = g.check_repo(REPO, {"README.md"}, "word " * 80 + "Limits", c)
        self.assertEqual(gaps, ["1 of the last 2 commits show a personal or work email."])
        self.assertNotIn("example.com", " ".join(gaps))

    def test_secret_file_is_flagged_but_an_example_is_not(self):
        f = lambda p: any("CHECK NOW" in x for x in g.check_repo(REPO, {p}, "", []))
        self.assertTrue(f("include/secrets.h")); self.assertTrue(f(".env"))
        self.assertFalse(f("include/secrets.example.h")); self.assertFalse(f(".env.example"))

    def test_finds_common_test_layouts(self):
        f = lambda p: any("no tests" in x for x in g.check_repo(REPO, {"main.py", p}, "", []))
        for p in ("tests/a.py", "test.mjs", "src/a_test.go", "src/a.spec.ts", "test_a.py"):
            self.assertFalse(f(p), p)
        self.assertTrue(f("latest.py")); self.assertTrue(f("contest/a.py"))

    def test_whole_review_with_a_fake_github(self):
        def fake(p):
            if p == "/users/me": return {"login": "me", "name": "Me", "bio": None, "blog": ""}
            if p.startswith("/users/me/repos"): return [REPO, dict(REPO, name="forked", fork=True), dict(REPO, name="old")]
            if "/git/trees/" in p: return {"tree": [{"path": "a.py", "type": "blob"}]}
            if p.endswith("/readme"): return {"content": base64.b64encode(b"hi").decode()}
            return []
        d = g.review("me", 1, get=fake)
        self.assertEqual(d["profile_gaps"], ["Profile has no bio.", "Profile has no link.", "Profile has no profile README."])
        self.assertEqual([r["name"] for r in d["repos"]], ["app"]); self.assertEqual(d["not_checked"], ["old"])
        self.assertIn("Has code, but no tests found.", g.as_text(d))


if __name__ == "__main__":
    unittest.main()
