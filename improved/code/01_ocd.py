"""01_ocd.py: build the hierarchy and the descriptions of the Chinese Occupational
Classification Dictionary 2022 (OCD) from the two public PDFs in inputs/.

Outputs (in out/):
  ocd_hierarchy_<edition>.tsv  one line per fine occupation: fine, small, medium, large codes, title
  ocd_descriptions.tsv         one line per fine occupation of the consultation draft: code, title, description
  ocd_counts.txt               counts per level for both editions, and the fine codes that differ

Switch: --edition draft|final picks which edition's fine codes the hierarchy uses (default draft,
the edition whose fine count equals the paper's 1636 and the only one with descriptions).
Run: python3 -I code/01_ocd.py [--edition draft]
"""
import argparse, collections, os, re, sys
import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INP = os.path.join(ROOT, "inputs")
OUT = os.path.join(ROOT, "out")
FINAL = os.path.join(INP, "中华人民共和国职业分类大典（2022年版）-分类体系.pdf")
DRAFT = os.path.join(INP, "中华人民共和国职业分类大典（2022年版）-社会公示稿.pdf")

FINE_RE = re.compile(r"(?<![\d-])([1-8]-\d\d-\d\d-\d\d)(?![\d-])")
# headings of medium and small categories: code then (GBM nnnnn) with ASCII or full-width parentheses
HEAD_RE = re.compile(r"(?<![\d-])([1-8]-\d\d(?:-\d\d)?)\s*[\(（]\s*GBM\s*(\d{5})\s*[\)）]\s*([^\n]*)")


FOOT_RE = re.compile(r"(?:[ \t]*\d[ \t]*\n)*(?:中华人民共和国\n职业分类大典（2022年版）|[1-8][（(]GBM\s*\d{5}[）)]\s*[^\n]*)\s*$")


def text_of(pdf, strip_running_heads=False):
    """Text of a PDF. With strip_running_heads, the page number and the running head printed at the foot of
    each page of the draft (the book title, or the large category's code and title) are removed."""
    pages = [p.get_text() for p in fitz.open(pdf)]
    if strip_running_heads:
        pages = [FOOT_RE.sub("\n", t) for t in pages]
    return "".join(pages)


def nows(s):
    return re.sub(r"\s+", "", s)


def heads(text):
    """Codes and titles of medium and small headings (title cut at the first line break, so it may be short)."""
    t = {}
    for m in HEAD_RE.finditer(text):
        code, title = m.group(1), m.group(3).strip()
        if code not in t or (title and not t[code]):
            t[code] = title
    return t


def counts(text):
    fine = set(FINE_RE.findall(text))
    h = heads(text)
    small = {c for c in h if len(c) == 7}
    medium = {c for c in h if len(c) == 4}
    large = {c[0] for c in fine} | {c[0] for c in medium}
    return fine, small, medium, large


def fine_titles(text):
    """Title of each fine code from its first listing line ("code title" on one line, wrapped titles joined
    until the next code or a blank-ish line)."""
    lines = text.split("\n")
    titles = {}
    for i, ln in enumerate(lines):
        m = re.match(r"\s*([1-8]-\d\d-\d\d-\d\d)\s+(.*)$", ln)
        if not m or m.group(1) in titles:
            continue
        parts = [m.group(2).strip()]
        j = i + 1
        # join wrapped title lines: short lines of Chinese characters with no code and no punctuation
        while j < len(lines) and re.fullmatch(r"[一-鿿（）()、\w]{1,12}", lines[j].strip() or "x!") \
                and not re.match(r"\s*[1-8]-\d\d", lines[j]) and not lines[j].strip().isdigit() \
                and lines[j].strip() not in ("L", "S", "L/S"):
            parts.append(lines[j].strip())
            j += 1
        titles[m.group(1)] = "".join(parts).strip()
    return titles


def descriptions(text, titles):
    """Description of each fine code in the draft: the stripped text after the code's last occurrence,
    up to the next code heading. Page running heads and page numbers are removed first."""
    body = text
    body = body.replace("中华人民共和国\n职业分类大典（2022年版）", "\n")
    body = re.sub(r"(?m)^[ \t]*\d{1,3}[ \t]*\n", "", body)  # page numbers (printed one digit per line)
    flat = nows(body)
    any_code = re.compile(r"(?<![\d-])[1-8]-\d\d(?:-\d\d){0,2}(?![\d-])")
    starts = {}
    for m in FINE_RE.finditer(flat):
        starts[m.group(1)] = m.end()  # last occurrence wins
    out = {}
    for code, s in starts.items():
        nxt = any_code.search(flat, s)
        seg = flat[s: nxt.start() if nxt else len(flat)]
        t = nows(titles.get(code, ""))
        title_ok = bool(t) and seg.startswith(t)
        if title_ok:
            seg = seg[len(t):]
        marker = ""
        mm = re.match(r"(L/S|L|S)(?=[\u4e00-\u9fff])", seg)
        if mm and title_ok:  # the draft marks green (L) and digital (S) occupations after the title
            marker, seg = mm.group(1), seg[mm.end():]
        out[code] = (seg, title_ok, marker)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edition", choices=["draft", "final"], default="draft")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    tf, td = text_of(FINAL), text_of(DRAFT)
    cf, cd = counts(tf), counts(td)
    rep = []
    for name, (fine, small, medium, large) in (("final", cf), ("draft", cd)):
        rep.append(f"{name}: large {len(large)}, medium {len(medium)}, small {len(small)}, fine {len(fine)}")
        kept = [c for c in fine if c[0] not in "178"]
        rep.append(f"{name}: fine outside large categories 1, 7, 8: {len(kept)}")
        med_with_fine = sorted({c[:4] for c in kept})
        rep.append(f"{name}: medium categories of large 2 to 6 with at least one fine occupation: {len(med_with_fine)}")
        rep.append(f"{name}: medium categories of large 2 to 6 with none: "
                   + ", ".join(sorted(c for c in medium if c[0] in "23456" and c not in med_with_fine)))
        rep.append(f"{name}: fine by large category: " + str(sorted(collections.Counter(c[0] for c in fine).items())))
    rep.append("fine in final, not in draft: " + ", ".join(sorted(cf[0] - cd[0])))
    rep.append("fine in draft, not in final: " + ", ".join(sorted(cd[0] - cf[0])))
    open(os.path.join(OUT, "ocd_counts.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))

    text = td if a.edition == "draft" else tf
    fine = cd[0] if a.edition == "draft" else cf[0]
    h = {**heads(tf), **heads(td)} if a.edition == "draft" else {**heads(td), **heads(tf)}
    ft = fine_titles(text)
    with open(os.path.join(OUT, f"ocd_hierarchy_{a.edition}.tsv"), "w") as f:
        f.write("fine\tsmall\tmedium\tlarge\tfine_title\tsmall_title\tmedium_title\n")
        for c in sorted(fine):
            f.write("\t".join([c, c[:7], c[:4], c[0], ft.get(c, ""), h.get(c[:7], ""), h.get(c[:4], "")]) + "\n")
    tds = text_of(DRAFT, strip_running_heads=True)
    d = descriptions(tds, fine_titles(tds))
    n_ok = sum(1 for v in d.values() if v[1])
    n_empty = sum(1 for v in d.values() if len(v[0]) < 10)
    with open(os.path.join(OUT, "ocd_descriptions.tsv"), "w") as f:
        f.write("fine\ttitle\ttitle_found_at_start\tmarker\tdescription\n")
        for c in sorted(d):
            f.write("\t".join([c, fine_titles(tds).get(c, ""), str(d[c][1]), d[c][2], d[c][0].replace("\t", " ")]) + "\n")
    msg = f"descriptions: {len(d)} fine codes, title found at start of {n_ok}, shorter than 10 characters: {n_empty}"
    print(msg)
    open(os.path.join(OUT, "ocd_counts.txt"), "a").write(msg + "\n")


if __name__ == "__main__":
    main()
