#!/usr/bin/env python3
"""Refresh the auto-generated publication list in profile/README.md
using the public ORCID API (no authentication required).
 
Replaces everything between the PUBLICATIONS:START / PUBLICATIONS:END
HTML comment markers with the most recent works on record.
"""
import json
import re
import sys
import urllib.request
 
ORCID = "0000-0002-3099-526X"
API_URL = f"https://pub.orcid.org/v3.0/{ORCID}/works"
README_PATH = "profile/README.md"
MAX_ITEMS = 8
START_MARKER = "<!-- PUBLICATIONS:START -->"
END_MARKER = "<!-- PUBLICATIONS:END -->"
 
 
def fetch_works():
    req = urllib.request.Request(API_URL, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)
 
 
def extract_entries(data):
    entries = []
    for group in data.get("group", []):
        summaries = group.get("work-summary", [])
        if not summaries:
            continue
        s = summaries[0]
        title = (s.get("title") or {}).get("title", {}) or {}
        title_value = title.get("value")
        if not title_value:
            continue
        journal = ((s.get("journal-title") or {}).get("value")) or ""
        pub_date = s.get("publication-date") or {}
        year = ((pub_date.get("year") or {}).get("value")) or ""
 
        doi = None
        for ext in (group.get("external-ids") or {}).get("external-id", []):
            if ext.get("external-id-type") == "doi":
                doi = ext.get("external-id-value")
                break
 
        entries.append(
            {
                "title": title_value.strip(),
                "journal": journal.strip(),
                "year": year,
                "doi": doi,
            }
        )
 
    # Newest first; entries without a year sink to the bottom.
    entries.sort(key=lambda e: e["year"] or "0", reverse=True)
    return entries
 
 
def format_markdown(entries):
    lines = []
    for e in entries[:MAX_ITEMS]:
        title = e["title"]
        if e["doi"]:
            title = f"[{title}](https://doi.org/{e['doi']})"
        meta = " · ".join(x for x in [e["journal"], e["year"]] if x)
        line = f"- **{title}**"
        if meta:
            line += f" — {meta}"
        lines.append(line)
    if not lines:
        lines = ["- _No publications retrieved from ORCID._"]
    return "\n".join(lines)
 
 
def update_readme(markdown_block):
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()
 
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL
    )
    if not pattern.search(content):
        print(f"Markers not found in {README_PATH}", file=sys.stderr)
        sys.exit(1)
 
    replacement = f"{START_MARKER}\n{markdown_block}\n{END_MARKER}"
    new_content = pattern.sub(replacement, content)
 
    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(new_content)
 
 
def main():
    data = fetch_works()
    entries = extract_entries(data)
    markdown_block = format_markdown(entries)
    update_readme(markdown_block)
 
 
if __name__ == "__main__":
    main()
