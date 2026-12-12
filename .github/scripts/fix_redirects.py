#!/usr/bin/env python3
"""Replace permanently redirected links in the link collections.

Reads the JSON report of lychee (run with --verbose --format json) and
rewrites links whose redirect chain consists only of permanent redirects
(301/308) to the final URL. Everything else is skipped or reported for
manual review.

Usage: fix_redirects.py <lychee.json> <output-dir> <file> [<file> ...]

Writes to <output-dir>:
  summary.md   full report (applied, review, skipped) for the job summary
  review.md    only the cases that need a human decision (issue body)
  commit.txt   commit message body listing the applied changes
Writes to $GITHUB_OUTPUT (if set): applied=<n>, review=<n>
"""

import json
import os
import re
import sys
from urllib.parse import urlsplit

PERMANENT = {301, 308}

# Sources that are short links on purpose; never expand them.
SHORT_LINK_HOSTS = {
    "aka.ms", "go.microsoft.com", "bit.ly", "t.co", "tinyurl.com",
    "lnkd.in", "youtu.be", "msft.it", "ow.ly",
}

LOGIN_HOSTS = {
    "login.microsoftonline.com", "login.live.com", "login.microsoft.com",
    "account.microsoft.com", "accounts.google.com",
}
LOGIN_PATH = re.compile(r"/(login|signin|sign-in|sign_in|auth|oauth2?|sso)(/|$|\?)", re.I)

LOCALE_SEGMENT = re.compile(r"^/[a-z]{2}-[a-z]{2}(?=/|$)", re.I)

IGNORE_FILE = ".redirectignore"

# Characters that may follow a URL in Markdown.
URL_END = r"(?=[)\]>\s\"'`]|$)"


def host_of(url):
    return (urlsplit(url).hostname or "").lower()


def bare_host(url):
    h = host_of(url)
    return h[4:] if h.startswith("www.") else h


def strip_locale(path):
    return LOCALE_SEGMENT.sub("", path)


def path_segments(url):
    path = strip_locale(urlsplit(url).path)
    return [s for s in path.split("/") if s]


def load_ignore_patterns():
    if not os.path.exists(IGNORE_FILE):
        return []
    patterns = []
    with open(IGNORE_FILE, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(re.compile(line))
    return patterns


def classify(origin, chain):
    """Return (action, reason). action: apply | review | skip."""
    codes = [hop.get("code") for hop in chain]
    final = chain[-1]["url"]
    o, f = urlsplit(origin), urlsplit(final)

    if host_of(origin) in SHORT_LINK_HOSTS:
        return "skip", "intentional short link"
    if not all(c in PERMANENT for c in codes):
        return "skip", "temporary redirect (" + "/".join(str(c) for c in codes) + ")"
    if host_of(final) in LOGIN_HOSTS or LOGIN_PATH.search(f.path):
        return "review", "target looks like a sign-in page"

    # Only the locale or the query string changed: intentional, keep the link.
    if (bare_host(origin) == bare_host(final)
            and strip_locale(o.path).rstrip("/") == strip_locale(f.path).rstrip("/")
            and (o.path.rstrip("/") != f.path.rstrip("/") or o.query != f.query)):
        return "skip", "locale or query change only"

    # PowerShell Gallery: /packages/Name -> /packages/Name/1.2.3 would pin a version.
    if bare_host(origin) == "powershellgallery.com":
        base = o.path.rstrip("/")
        if f.path.rstrip("/").lower().startswith(base.lower() + "/"):
            return "skip", "PowerShell Gallery version pin"

    if bare_host(origin) != bare_host(final):
        return "review", "target is on another domain"

    if bare_host(final) == "learn.microsoft.com":
        segs = path_segments(final)
        if "previous-versions" in segs:
            return "review", "moved to previous-versions (likely retired)"
        if len(segs) <= 2 and len(path_segments(origin)) > 2:
            return "review", "redirects to a hub page (likely retired)"

    return "apply", "permanent redirect"


def url_pattern(url):
    """Regex for the URL in Markdown, optional trailing slash and fragment."""
    base = url.rstrip("/") if urlsplit(url).path not in ("", "/") else url
    return re.compile(re.escape(base) + r"/?(#[^)\]>\s\"'`]*)?" + URL_END)


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    report, outdir, files = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(outdir, exist_ok=True)

    with open(report, encoding="utf-8") as fh:
        data = json.load(fh)

    # origin -> chain (deduplicated over all inputs)
    redirects = {}
    for entries in (data.get("redirect_map") or {}).values():
        for entry in entries:
            if entry.get("redirects"):
                redirects[entry["origin"]] = entry["redirects"]

    ignore = load_ignore_patterns()
    contents = {}
    for name in files:
        with open(name, encoding="utf-8") as fh:
            contents[name] = fh.read()

    applied, review, skipped = [], [], []
    for origin, chain in sorted(redirects.items()):
        final = chain[-1]["url"]
        codes = "/".join(str(h.get("code")) for h in chain)
        if any(p.search(origin) for p in ignore):
            skipped.append((origin, final, codes, "listed in " + IGNORE_FILE, []))
            continue
        action, reason = classify(origin, chain)
        if action == "skip":
            skipped.append((origin, final, codes, reason, []))
            continue
        if action == "review":
            review.append((origin, final, codes, reason, []))
            continue

        pattern = url_pattern(origin)
        hits, notes = [], []

        for name, text in contents.items():
            def repl(m):
                frag = m.group(1) or ""
                if frag and urlsplit(final).fragment == "":
                    notes.append("anchor " + frag + " kept, check that it still exists")
                    return final + frag
                return final
            new_text, n = pattern.subn(repl, text)
            if n:
                contents[name] = new_text
                hits.append("%s (%d)" % (os.path.normpath(name), n))
        if hits:
            applied.append((origin, final, codes, ", ".join(hits), sorted(set(notes))))
        else:
            skipped.append((origin, final, codes, "URL not found verbatim in the files", []))

    for name, text in contents.items():
        with open(name, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)

    def table(rows, last):
        if not rows:
            return "_None._\n"
        out = ["| Old URL | New URL | Codes | " + last + " |", "|---|---|---|---|"]
        for origin, final, codes, info, notes in rows:
            extra = (" ⚠️ " + "; ".join(notes)) if notes else ""
            out.append("| %s | %s | %s | %s%s |" % (origin, final, codes, info, extra))
        return "\n".join(out) + "\n"

    summary = (
        "## Redirect fixer\n\n"
        "### Applied (%d)\n\n%s\n"
        "### Needs review (%d)\n\n%s\n"
        "### Skipped (%d)\n\n%s"
        % (len(applied), table(applied, "File"),
           len(review), table(review, "Reason"),
           len(skipped), table(skipped, "Reason"))
    )
    with open(os.path.join(outdir, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write(summary)

    with open(os.path.join(outdir, "review.md"), "w", encoding="utf-8") as fh:
        fh.write(
            "These links redirect permanently, but the redirect fixer did not replace them "
            "automatically. Update the link by hand, or add a regex for the old URL to `"
            + IGNORE_FILE + "` to accept it.\n\n" + table(review, "Reason"))

    with open(os.path.join(outdir, "commit.txt"), "w", encoding="utf-8") as fh:
        for origin, final, codes, info, notes in applied:
            fh.write("- %s\n  -> %s\n" % (origin, final))
            for note in notes:
                fh.write("  NOTE: %s\n" % note)

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as fh:
            fh.write("applied=%d\nreview=%d\n" % (len(applied), len(review)))

    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
