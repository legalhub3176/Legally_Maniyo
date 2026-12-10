#!/usr/bin/env python3
"""Build the section search index for the Bare Acts search on the home page.

Input : plain-text files (one per Act) listed in SOURCES below.
Output: jurisdefenceai/search/<slug>.js   -> window.JD_SEARCH["<slug>"] = {...}
        jurisdefenceai/search/index.js    -> window.JD_SEARCH_INDEX = [...]

Section detection is approximate: a line that starts with a section number
followed by a capitalised heading ("302. Murder." or "12A. Title") begins a
new section. Every result shows the Act's PDF so the user can check the text.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "jurisdefenceai", "search")

# slug -> (display name, PDF path relative to the site root, text file)
SOURCES = {}

HEADING = re.compile(r"^\s{0,12}(\d{1,4}[A-Z]{0,2})\.\s+([A-Z][^\n]{2,120})$")
MAX_SECTION_CHARS = 30000


def clean(text):
    text = text.replace("\f", "\n").replace("\r", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"IndiaCode\s*\d+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_sections(text):
    sections = []
    current = None
    for line in text.split("\n"):
        m = HEADING.match(line)
        if m:
            if current:
                sections.append(current)
            current = {"no": m.group(1), "title": m.group(2).strip(), "body": []}
        elif current is not None:
            current["body"].append(line.strip())
    if current:
        sections.append(current)
    # Table-of-contents lines have no body text: drop them. If a number repeats
    # (contents page plus the operative text), keep the entry with the longest body.
    best = {}
    for s in sections:
        body = clean(" ".join(s["body"]))[:MAX_SECTION_CHARS]
        if len(body) < 20:
            continue
        item = {"no": s["no"], "title": s["title"][:160], "text": body}
        if s["no"] not in best or len(body) > len(best[s["no"]]["text"]):
            best[s["no"]] = item
    return list(best.values())


def build(slug, name, pdf, txt_path):
    with open(txt_path, encoding="utf-8", errors="replace") as fh:
        text = clean(fh.read())
    sections = split_sections(text)
    return {"slug": slug, "name": name, "pdf": pdf, "sections": sections}


def main(sources_file):
    with open(sources_file, encoding="utf-8") as fh:
        entries = json.load(fh)
    os.makedirs(OUT, exist_ok=True)
    index = []
    for e in entries:
        data = build(e["slug"], e["name"], e["pdf"], e["text"])
        if not data["sections"]:
            print("skip (no sections found):", e["slug"], file=sys.stderr)
            continue
        path = os.path.join(OUT, e["slug"] + ".js")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("window.JD_SEARCH=window.JD_SEARCH||{};window.JD_SEARCH[%s]=%s;\n"
                     % (json.dumps(e["slug"]), json.dumps(data, ensure_ascii=False)))
        index.append({"slug": e["slug"], "name": e["name"], "pdf": e["pdf"],
                      "count": len(data["sections"])})
        print("%-55s %5d sections" % (e["slug"], len(data["sections"])))
    with open(os.path.join(OUT, "index.js"), "w", encoding="utf-8") as fh:
        fh.write("window.JD_SEARCH_INDEX=%s;\n" % json.dumps(index, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
