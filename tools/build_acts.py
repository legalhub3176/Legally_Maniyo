#!/usr/bin/env python3
"""
Build the Bare Acts library for JurisDefenceAI from official Act text.

INPUT : tools/acts_manifest.json (one entry per Act: slug, name, year, cat, pdf, text)
        and a folder containing <slug>.txt for each Act whose PDF has a text layer
        (text from a PDF: pdftotext -layout "Act.pdf" <slug>.txt;
         scanned PDFs: OCR first, e.g. with tesseract).
OUTPUT: jurisdefenceai/acts/<slug>.js        full section text, loaded when an Act is opened
        jurisdefenceai/acts-index.js         list of Acts for the library and the section index

Usage:  python3 tools/build_acts.py path/to/txt-folder
Only the Acts listed in ACTS are built. Check the report: it prints the number of
sections found and the first and last section numbers for each Act.
"""
import json, os, re, sys, collections

# slug: (Act name exactly as it should appear, year, category, short description)

HEADER = re.compile(r"^\s{0,12}([0-9OolIS|]{1,3})\s?([A-Z]{0,2})\s?\.\s+(\S.*)$")
OCR_FIX = str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "|": "1", "S": "5"})

def header_number(tok):
    n = int(tok.translate(OCR_FIX))
    return n

def clean_lines(text):
    lines = [l.rstrip() for l in text.splitlines()]
    # drop page furniture that repeats (page numbers, running headers)
    counts = collections.Counter(l.strip() for l in lines if 0 < len(l.strip()) < 100)
    out = []
    for l in lines:
        s = l.strip()
        if re.fullmatch(r"\d{1,4}", s): continue
        if re.search(r"[A-Z]{4,}[ A-Z,.()]*ACT,?\s+\d{4}", s) or re.search(r"\[\s*S\.\s*\d", s): continue
        if re.fullmatch(r"[-–—_ ]{3,}", s): continue
        if len(s) < 100 and counts[s] >= 4 and not HEADER.match(l): continue
        out.append(l)
    return out

def is_strong(rest):
    r = rest.strip()
    return bool(re.search(r"[—–―]", r[:220])) or (r.endswith(".") and len(r) < 140 and r[:1].isupper())
FOOTNOTE = re.compile(r"\.{5,}|^(Subs|Ins|Omitted|Added|Rep|Substituted|Inserted|Prior|The Bill|Received|The salient)", re.I)

def find_sections(lines):
    """Pick the increasing sequence of section headings that covers the most body text.
    Table-of-contents lines and footnotes are short or filtered, so the body wins."""
    cands = []
    for i, l in enumerate(lines):
        m = HEADER.match(l)
        if not m or FOOTNOTE.search(m.group(3)):
            continue
        base = header_number(m.group(1))
        if base < 1 or base > 999:
            continue
        cands.append((i, base, m.group(2), m.group(3)))
    n = len(cands)
    if n == 0:
        return []
    span = [((cands[j + 1][0] if j + 1 < n else len(lines)) - cands[j][0]) for j in range(n)]
    best = [0] * n
    prev = [-1] * n
    W = 100000  # one section outweighs any amount of text, so more sections win; text length breaks ties
    for j in range(n):
        best[j] = W + span[j]
        for i in range(j):
            bi, bj = cands[i][1], cands[j][1]
            ok = (bj > bi and bj - bi <= 6) or (bj == bi and cands[j][2] and cands[j][2] != cands[i][2])
            if ok and best[i] + W + span[j] > best[j]:
                best[j] = best[i] + W + span[j]; prev[j] = i
    end = max(range(n), key=lambda j: best[j])
    chain = []
    while end != -1:
        chain.append(cands[end]); end = prev[end]
    return list(reversed(chain))

def paragraphs(block):
    paras, cur = [], []
    for l in block:
        s = l.strip()
        if not s: 
            if cur: paras.append(" ".join(cur)); cur = []
            continue
        if re.match(r"^\(\s?[0-9a-zivx]+\s?\)", s) and cur:
            paras.append(" ".join(cur)); cur = []
        cur.append(s)
    if cur: paras.append(" ".join(cur))
    return [re.sub(r"\s+", " ", p).strip() for p in paras]

def split(text):
    lines = clean_lines(text)
    chain = find_sections(lines)
    sections = []
    for k, (i, base, suf, rest) in enumerate(chain):
        end = chain[k+1][0] if k + 1 < len(chain) else len(lines)
        no = f"{base}{suf}"
        head = re.split(r"\s[—–-]{1,2}\s|\.\s|\.$", rest, maxsplit=1)[0].strip()
        title = head[:140] if head else ""
        body_lines = [rest] + lines[i+1:end]
        sections.append({"no": no, "title": title, "paras": paragraphs(body_lines)})
    return sections

def main():
    if len(sys.argv) != 2:
        print(__doc__); sys.exit(1)
    src = sys.argv[1]
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, "..")
    site = os.path.join(root, "jurisdefenceai")
    os.makedirs(os.path.join(site, "acts"), exist_ok=True)
    with open(os.path.join(here, "acts_manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    index = []
    kept = set()
    print(f"{'ACT':55s} {'SECTIONS':>8s}  FIRST  LAST")
    for m in manifest:
        slug, name = m["slug"], m["name"]
        secs = []
        path = os.path.join(src, slug + ".txt")
        if os.path.exists(path):
            with open(path, encoding="utf-8", errors="replace") as f:
                secs = split(f.read())
        # Only keep section text when extraction looks complete enough; otherwise the
        # library opens the original PDF (the agreed fallback for unreliable OCR).
        # A usable run must start at section 1 and have at least 5 sections.
        if len(secs) < 5 or not re.match(r"^1[A-Z]{0,2}$", secs[0]["no"]):
            secs = []
        if secs:
            kept.add(slug)
            out = os.path.join(site, "acts", slug + ".js")
            with open(out, "w", encoding="utf-8") as f:
                f.write(f"(window.JD_OFFICIAL = window.JD_OFFICIAL || {{}})[{json.dumps(name)}] = "
                        + json.dumps({f"Section {s['no']}": "\n\n".join(s['paras']) for s in secs}, ensure_ascii=False)
                        + ";\n(window.JD_ACT_TITLES = window.JD_ACT_TITLES || {})[" + json.dumps(name) + "] = "
                        + json.dumps({f"Section {s['no']}": s['title'] for s in secs}, ensure_ascii=False) + ";\n")
        index.append({"name": name, "cat": m["cat"], "year": str(m["year"]), "desc": m["desc"],
                      "slug": slug if secs else None, "pdf": m.get("pdf"),
                      "sections": [f"Section {s['no']} – {s['title'] or 'Section ' + s['no']}" for s in secs]})
        status = f"{secs[0]['no']:>5s}  {secs[-1]['no']:>5s}" if secs else "PDF only"
        print(f"{name[:55]:55s} {len(secs):8d}  {status}")
    # remove stale generated files for Acts that no longer have section text
    for fn in os.listdir(os.path.join(site, "acts")):
        if fn.endswith(".js") and fn[:-3] not in kept:
            os.remove(os.path.join(site, "acts", fn))
    with open(os.path.join(site, "acts-index.js"), "w", encoding="utf-8") as f:
        f.write("// Bare Act index – generated by tools/build_acts.py. Do not edit by hand.\n")
        f.write("window.JD_ACT_INDEX = " + json.dumps(index, ensure_ascii=False, indent=1) + ";\n")
    print(f"\nWritten {len(index)} Acts ({len(kept)} with section text, {len(index)-len(kept)} PDF only)")

if __name__ == "__main__":
    main()
