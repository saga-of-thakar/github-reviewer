#!/usr/bin/env python3
"""Collect the facts a stranger can see on a public GitHub profile. Read-only, standard library only.

Usage: python3 review_github.py <username> [--repos N] [--json]

It reports facts and gaps. It gives no score: judging the work needs a reader (see skill/SKILL.md).
Works without a login (GitHub allows 60 requests an hour). Set GITHUB_TOKEN for more.
It never clones, installs or runs anyone's code.
"""
import argparse, base64, json, os, re, sys, urllib.error, urllib.parse, urllib.request

API = "https://api.github.com"
TEST = re.compile(r"(^|/)(tests?|spec|__tests__)(/|$)|(^|/)test[_.-][^/]*$|[^/]*[._-](test|spec)\.[a-z]+$|(^|/)test\.[a-z]+$", re.I)
RISKY = re.compile(r"(^|/)(\.env(\.(local|production))?|secrets?\.(h|json|ya?ml|toml)|credentials(\.json)?|id_rsa|[^/]+\.pem)$", re.I)


def get(path):
    """GET a GitHub API path. Returns None for 404 and for an empty repo (409)."""
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json", "User-Agent": "github-reviewer"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (404, 409):
            return None
        if e.code in (403, 429):
            sys.exit("GitHub refused the request, probably its hourly limit. Wait, or set GITHUB_TOKEN.")
        raise


def broken_local_links(readme, paths):
    """Links in the README that point to files the repo does not have."""
    dirs = {"/".join(p.split("/")[:i]) for p in paths for i in range(1, p.count("/") + 1)}
    bad = []
    for link in re.findall(r"\]\(([^)\s]+)\)|(?:src|href)=\"([^\"]+)\"", readme):
        t = urllib.parse.unquote((link[0] or link[1]).split("#")[0].split("?")[0])
        if not t or re.match(r"[a-z]+:|//", t, re.I) or t.startswith(".."):
            continue
        t = t.removeprefix("./").strip("/")
        if t and t not in paths and t not in dirs and t not in bad:
            bad.append(t)
    return bad


def private_emails(commits):
    """How many of these commits show an author email that is not a GitHub noreply address."""
    return sum(1 for c in commits if (e := ((c.get("commit") or {}).get("author") or {}).get("email", ""))
               and not e.endswith("noreply.github.com"))


def check_profile(u, has_readme):
    gaps = [n for n, ok in (("name", u.get("name")), ("bio", u.get("bio")), ("link", u.get("blog")), ("profile README", has_readme)) if not ok]
    return [f"Profile has no {g}." for g in gaps]


def check_repo(r, paths, readme, commits):
    out = []
    if not r.get("description"):
        out.append("No description.")
    if not readme:
        out.append("No README.")
    else:
        if len(readme.split()) < 60:
            out.append("README is very short.")
        bad = broken_local_links(readme, paths)
        if bad:
            out.append("README links to missing files: " + ", ".join(bad[:5]) + ".")
        if not re.search(r"limit|not (yet )?tested|known issue|caveat", readme, re.I):
            out.append("README does not state any limits.")
    code = any(re.search(r"\.(py|js|ts|tsx|go|rs|swift|java|kt|c|cpp|rb|sh)$", p) for p in paths)
    if code and not any(TEST.search(p) for p in paths):
        out.append("Has code, but no tests found.")
    if not r.get("license"):
        out.append("No licence, so nobody may safely reuse it.")
    risky = [p for p in paths if RISKY.search(p)]
    if risky:
        out.append("CHECK NOW, may hold secrets: " + ", ".join(risky[:5]) + ".")
    n = private_emails(commits)
    if n:
        out.append(f"{n} of the last {len(commits)} commits show a personal or work email.")
    return out


def review(user, limit, get=get):
    q = urllib.parse.quote(user, safe="")
    u = get(f"/users/{q}")
    if not u:
        sys.exit(f"No GitHub user called {user}.")
    repos = [r for r in get(f"/users/{q}/repos?per_page=100&type=owner&sort=pushed") or [] if not r["fork"]]
    has_readme = any(r["name"].lower() == u["login"].lower() for r in repos)
    work = [r for r in repos if r["name"].lower() != u["login"].lower()]
    res = {"user": u["login"], "profile_gaps": check_profile(u, has_readme), "repos": [], "not_checked": [r["name"] for r in work[limit:]]}
    for r in work[:limit]:
        base = f"/repos/{q}/{r['name']}"
        tree = get(f"{base}/git/trees/{urllib.parse.quote(r['default_branch'], safe='')}?recursive=1") or {}
        paths = {t["path"] for t in tree.get("tree", []) if t["type"] == "blob"}
        rd = get(f"{base}/readme")
        readme = base64.b64decode(rd["content"]).decode("utf-8", "replace") if rd else ""
        commits = get(f"{base}/commits?per_page=100") or []
        res["repos"].append({"name": r["name"], "description": r.get("description"), "language": r.get("language"),
                             "files": len(paths), "last_push": r["pushed_at"][:10], "demo": r.get("homepage") or None,
                             "gaps": check_repo(r, paths, readme, commits)})
    return res


def as_text(d):
    out = [f"# What a stranger sees: {d['user']}", ""]
    out += [f"- {g}" for g in d["profile_gaps"]] or ["- Profile basics are all there."]
    for r in d["repos"]:
        out += ["", f"## {r['name']}", f"{r['description'] or '(no description)'}",
                f"{r['language'] or 'No main language'}, {r['files']} files, last push {r['last_push']}" + (f", demo: {r['demo']}" if r["demo"] else ""), ""]
        out += [f"- {g}" for g in r["gaps"]] or ["- No gaps found by these checks."]
    if d["not_checked"]:
        out += ["", "Not checked (use --repos to include more): " + ", ".join(d["not_checked"])]
    return "\n".join(out + ["", "These are facts, not a score. Next: read the code (skill/SKILL.md)."])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("user"); ap.add_argument("--repos", type=int, default=12); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    d = review(a.user, a.repos)
    print(json.dumps(d, indent=2) if a.json else as_text(d))


if __name__ == "__main__":
    main()
