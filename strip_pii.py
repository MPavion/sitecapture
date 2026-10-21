#!/usr/bin/env python3
"""
strip_pii.py — Remove account-holder PII from a SiteCapture offline scrape.

Usage:
    python strip_pii.py <output_folder> [options]

Options:
    --dry-run      Report what would change without writing files.
    --name NAME    Literal name string to redact (repeatable).
    --email EMAIL  Literal email to redact (repeatable).

Default behaviour (no flags):
  Removes two structural elements that appear in every page of a logged-in
  portal scrape:
    • _profileContainer_*   navbar top-right initials icon + link to /profile
    • _userContainer_*      location-bar user-name chip + link to /profile
  Replaces any literal name / email strings passed via --name / --email.
  Replaces the /profile page with a blank stub so no personal data is served.
"""

import os
import re
import sys
import argparse
from pathlib import Path

try:
    from bs4 import BeautifulSoup, Tag  # noqa: F401
    BS4_OK = True
except ImportError:
    Tag = None  # type: ignore
    BS4_OK = False


# CSS class substrings — any element whose class attribute contains one of
# these strings will be removed from every HTML page.
_REMOVE_CLASS_PATTERNS = [
    "_profileContainer_",   # top-right navbar initials icon
    "_userContainer_",      # location-bar name chip
]

_PROFILE_STUB = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Hook Point Portal</title>
</head>
<body>
  <p>Profile page removed.</p>
</body>
</html>
"""


def _class_contains(patterns: list[str], cls_value) -> bool:
    """Return True if any pattern is found in the element's class string."""
    if not cls_value:
        return False
    if isinstance(cls_value, list):
        joined = " ".join(cls_value)
    else:
        joined = str(cls_value)
    return any(p in joined for p in patterns)


def clean_html(html_bytes: bytes, remove_patterns: list[str],
               replacements: dict[str, str]) -> tuple[bytes, int]:
    """
    Clean PII from *html_bytes*.

    Returns (cleaned_bytes, change_count).
    change_count == 0 means nothing needed changing.
    """
    changes = 0

    if BS4_OK:
        soup = BeautifulSoup(html_bytes, "lxml")

        # Collect before decomposing — modifying the tree during iteration is unsafe.
        to_remove = [
            tag for tag in soup.find_all(True)
            if isinstance(tag, Tag) and _class_contains(remove_patterns, tag.get("class"))
        ]
        for tag in to_remove:
            tag.decompose()
            changes += 1

        html_str = str(soup)
    else:
        # Regex fallback — less precise but functional
        html_str = html_bytes.decode("utf-8", errors="replace")
        for pat in remove_patterns:
            # Match opening tag containing the pattern through to closing tag.
            # Works for simple inline elements; may mis-match deeply nested tags.
            new_str = re.sub(
                rf'<[^>]+\b{re.escape(pat)}[^>]*>.*?</[a-z]+>',
                '', html_str, flags=re.DOTALL | re.IGNORECASE
            )
            if new_str != html_str:
                changes += 1
            html_str = new_str

    for src, dst in replacements.items():
        if src in html_str:
            html_str = html_str.replace(src, dst)
            changes += 1

    return html_str.encode("utf-8"), changes


def strip_scrape(root: Path, remove_patterns: list[str],
                 replacements: dict[str, str], dry_run: bool,
                 log_fn=print) -> tuple[int, int]:
    """
    Strip PII from all HTML files under *root*.

    Returns (cleaned, skipped).  Pass log_fn to redirect output (e.g. to the
    SiteCapture UI log); defaults to print for CLI use.
    """
    html_files = list(root.rglob("*.html"))
    if not html_files:
        log_fn(f"No HTML files found under {root}")
        return 0, 0

    cleaned = 0
    skipped = 0

    for fpath in sorted(html_files):
        rel = fpath.relative_to(root)
        raw = fpath.read_bytes()
        new_bytes, changes = clean_html(raw, remove_patterns, replacements)

        if changes == 0:
            skipped += 1
            continue

        cleaned += 1
        if dry_run:
            log_fn(f"  [dry-run] would clean ({changes} change(s)): {rel}")
        else:
            fpath.write_bytes(new_bytes)

    # Blank every profile/index.html found anywhere under root
    # (handles archives where the site lives in a subdomain subfolder)
    stub_bytes = _PROFILE_STUB.encode("utf-8")
    for profile_page in sorted(root.rglob("profile/index.html")):
        if profile_page.read_bytes() != stub_bytes:
            rel = profile_page.relative_to(root)
            if dry_run:
                log_fn(f"  [dry-run] would blank: {rel}")
            else:
                profile_page.write_bytes(stub_bytes)
                log_fn(f"  blanked: {rel}")
                cleaned += 1

    return cleaned, skipped


def main():
    parser = argparse.ArgumentParser(
        description="Remove account-holder PII from a SiteCapture offline scrape."
    )
    parser.add_argument("folder", help="Root output folder of the scrape")
    parser.add_argument("--dry-run", action="store_true",
                        help="Report changes without writing files")
    parser.add_argument("--name", action="append", default=[],
                        metavar="NAME",
                        help="Literal name string to redact (use multiple times)")
    parser.add_argument("--email", action="append", default=[],
                        metavar="EMAIL",
                        help="Literal email address to redact (use multiple times)")
    args = parser.parse_args()

    root = Path(args.folder)
    if not root.is_dir():
        print(f"Error: '{root}' is not a directory.")
        sys.exit(1)

    if not BS4_OK:
        print("Warning: BeautifulSoup4 not installed. Falling back to regex mode.")
        print("         Install with:  pip install beautifulsoup4 lxml")

    replacements: dict[str, str] = {}
    for name in args.name:
        replacements[name] = "Member"
    for email in args.email:
        replacements[email] = "member@example.com"

    print(f"Scanning: {root}")
    if args.dry_run:
        print("(dry-run mode — no files will be written)")
    print()

    cleaned, skipped = strip_scrape(root, _REMOVE_CLASS_PATTERNS, replacements, args.dry_run)
    print()
    if args.dry_run:
        print(f"Dry run complete. {cleaned} file(s) would be modified, {skipped} already clean.")
    else:
        print(f"Done. {cleaned} file(s) modified, {skipped} already clean.")


if __name__ == "__main__":
    main()
