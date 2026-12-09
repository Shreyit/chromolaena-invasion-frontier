"""Convert the final Word report into a LaTeX project (main.tex + figures/).

Keeps the Word document's text, numbering, figures, tables and footnotes; drops the
table of contents and running header; keeps only references cited in the text, with
clickable DOIs.

Run:  python docs/report/latex/docx_to_latex.py docs/report/Shreyit_m2024bsass027_Chromolaena_odorata.docx
Then: cd docs/report/latex && pdflatex main.tex && pdflatex main.tex
"""
from pathlib import Path
import re, sys, zipfile

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
OUT = Path(__file__).resolve().parent
TEXT_WIDTH_EMU = 6.27 * 914400  # A4 with 1-inch margins

SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def esc(text):
    text = "".join(SPECIAL.get(c, c) for c in text)
    text = text.replace("|", r"\textbar{}")
    return text


def is_on(el):
    return el is not None and el.get(W + "val") not in ("0", "false")


class Converter:
    def __init__(self, docx):
        self.z = zipfile.ZipFile(docx)
        self.doc = etree.fromstring(self.z.read("word/document.xml"))
        rels = etree.fromstring(self.z.read("word/_rels/document.xml.rels"))
        self.rels = {r.get("Id"): r.get("Target") for r in rels}
        self.footnotes = {}
        if "word/footnotes.xml" in self.z.namelist():
            for fn in etree.fromstring(self.z.read("word/footnotes.xml")).findall(W + "footnote"):
                fid = int(fn.get(W + "id"))
                if fid > 0:
                    self.footnotes[fid] = " ".join(self.runs(p) for p in fn.findall(W + "p")).strip()
        (OUT / "figures").mkdir(exist_ok=True)
        self.fig_count = 0

    # ------------------------------------------------------------ inline text
    def runs(self, p):
        out = []
        for r in p.iter(W + "r"):
            rpr = r.find(W + "rPr")
            bold = rpr is not None and is_on(rpr.find(W + "b"))
            ital = rpr is not None and is_on(rpr.find(W + "i"))
            sup = rpr is not None and rpr.find(W + "vertAlign") is not None and \
                rpr.find(W + "vertAlign").get(W + "val") == "superscript"
            text = ""
            for child in r:
                if child.tag == W + "t":
                    text += child.text or ""
                elif child.tag == W + "tab":
                    text += " "
                elif child.tag == W + "footnoteReference":
                    out.append(("fn", int(child.get(W + "id"))))
            if not text:
                continue
            out.append(("t", text, bold, ital, sup))
        # merge neighbours with identical formatting so italics are not fragmented
        merged = []
        for item in out:
            if merged and item[0] == "t" and merged[-1][0] == "t" and merged[-1][2:] == item[2:]:
                merged[-1] = ("t", merged[-1][1] + item[1], *item[2:])
            else:
                merged.append(item)
        latex = ""
        for item in merged:
            if item[0] == "fn":
                latex += r"\footnote{" + self.footnotes.get(item[1], "") + "}"
                continue
            _, text, bold, ital, sup = item
            body = self.linkify(text)
            if sup:
                body = r"\textsuperscript{" + body + "}"
            if ital:
                body = r"\textit{" + body + "}"
            if bold:
                body = r"\textbf{" + body + "}"
            latex += body
        return re.sub(r"\s+", " ", latex)

    def linkify(self, text):
        parts = re.split(r"(https?://\S+?)(?=[\s]|$)", text)
        out = ""
        for part in parts:
            if re.match(r"https?://", part):
                url = part.rstrip(".,;)")
                tail = part[len(url):]
                out += r"\url{" + url.replace("%", r"\%").replace("#", r"\#") + "}" + esc(tail)
            else:
                out += esc(part)
        return out

    @staticmethod
    def plain(el):
        return "".join(t.text or "" for t in el.iter(W + "t")).strip()

    # ------------------------------------------------------------ blocks
    def image(self, p):
        blip = p.find(".//" + A + "blip")
        target = self.rels[blip.get(R + "embed")]
        self.fig_count += 1
        data = self.z.read("word/" + target)
        name = f"figure_{self.fig_count:02d}.png"
        (OUT / "figures" / name).write_bytes(data)
        extent = p.find(".//" + WP + "extent")
        width = min(int(extent.get("cx")) / TEXT_WIDTH_EMU, 1.0) if extent is not None else 1.0
        return name, width

    def table(self, tbl, caption):
        grid = [int(g.get(W + "w")) for g in tbl.find(W + "tblGrid").findall(W + "gridCol")]
        total = sum(grid)
        rows = [[" ".join(self.runs(p) for p in tc.findall(W + "p")).strip() for tc in tr.findall(W + "tc")]
                for tr in tbl.findall(W + "tr")]
        numeric = []
        for j in range(len(grid)):
            body = [re.sub(r"\\textbf\{|\}|\\%|\s", "", r[j]) for r in rows[1:] if j < len(r)]
            numeric.append(bool(body) and all(re.fullmatch(r"[−\-\d.,±/%]+|—|NaN", b) for b in body if b))
        cols = "".join(
            (r">{\raggedleft\arraybackslash}" if numeric[j] and j > 0 else r">{\raggedright\arraybackslash}")
            + f"p{{\\dimexpr{0.99 * w / total:.3f}\\linewidth-2\\tabcolsep\\relax}}" for j, w in enumerate(grid))
        lines = [r"\begin{table}[H]", r"\centering", r"\small", caption,
                 r"\begin{tabular}{@{}" + cols + r"@{}}", r"\toprule"]
        header = " & ".join(r"\textbf{" + re.sub(r"^\\textbf\{(.*)\}$", r"\1", c) + "}" for c in rows[0])
        lines += [header + r" \\", r"\midrule"]
        lines += [" & ".join(r) + r" \\" for r in rows[1:]]
        lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}", ""]
        return "\n".join(lines)

    def caption(self, p, kind):
        text = self.runs(p)
        m = re.match(r"\\textbf\{((?:Figure|Table) [A-Z]?\d+)\.\s*\}\s*(.*)", text) or \
            re.match(r"((?:Figure|Table) [A-Z]?\d+)\.\s*(.*)", text)
        label, rest = (m.group(1), m.group(2)) if m else (kind, text)
        return r"\caption*{\textbf{" + label + r".} " + rest.strip() + "}"

    # ------------------------------------------------------------ document
    def convert(self):
        body = list(self.doc.find(W + "body"))
        out, i = [], 0

        # title page = paragraphs before the first page break
        title = []
        while i < len(body):
            el = body[i]
            title.append(el)
            i += 1
            if el.findall(f".//{W}br[@{W}type='page']"):
                break
        tparas = [self.runs(p) for p in title if p.tag == W + "p" and self.plain(p)]
        out += [r"\begin{titlepage}", r"\centering", r"\vspace*{4cm}",
                r"{\LARGE\bfseries " + re.sub(r"\\textbf\{([^{}]*)\}", r"\1", tparas[0]) + r"\par}",
                r"\vspace{1.2cm}"]
        out += [r"{\large " + t + r"\par}\vspace{0.25cm}" for t in tparas[1:4]]
        out += [r"\vspace{2cm}"] + [t + r"\par\vspace{0.2cm}" for t in tparas[4:]]
        out += [r"\vfill", r"\end{titlepage}", ""]

        cited = None
        in_refs = False
        refs = []
        list_open = False
        while i < len(body):
            el = body[i]
            tag = el.tag.replace(W, "")
            if tag == "tbl":
                prev = out.pop() if out and out[-1].startswith("%CAPTION%") else ""
                out.append(self.table(el, prev.replace("%CAPTION%", "")))
                i += 1
                continue
            if tag != "p":
                i += 1
                continue
            style = el.find(f"{W}pPr/{W}pStyle")
            style = style.get(W + "val") if style is not None else ""
            text = self.plain(el)
            is_list = el.find(f"{W}pPr/{W}numPr") is not None
            if list_open and not is_list:
                out.append(r"\end{itemize}")
                list_open = False
            if el.find(".//" + A + "blip") is not None:
                name, width = self.image(el)
                cap = ""
                if i + 1 < len(body) and self.plain(body[i + 1]).startswith("Figure"):
                    cap = self.caption(body[i + 1], "Figure")
                    i += 1
                out += [r"\begin{figure}[H]", r"\centering",
                        rf"\includegraphics[width={width:.2f}\linewidth]{{figures/{name}}}", cap, r"\end{figure}", ""]
                i += 1
                continue
            if el.findall(f".//{W}br[@{W}type='page']") and not text:
                out.append(r"\clearpage")
                i += 1
                continue
            if not text:
                i += 1
                continue
            if style == "Heading1":
                if in_refs:
                    in_refs = False
                    out += self.reference_block(refs, cited)
                if text == "References":
                    in_refs = True
                    cited = self.cited_text(out)
                    out.append(r"\section*{References}")
                elif text == "Appendix":
                    out.append(r"\section*{Appendix}")
                else:
                    out.append(r"\section*{" + esc(text) + "}")
                i += 1
                continue
            if style == "Heading2":
                out.append(r"\subsection*{" + esc(text) + "}")
                i += 1
                continue
            if in_refs:
                if text.startswith("Data sources"):
                    out += self.reference_block(refs, cited)
                    refs = []
                    in_refs = False
                    out += ["", r"\noindent " + self.runs(el), ""]
                else:
                    refs.append((text, self.runs(el)))
                i += 1
                continue
            if re.match(r"Table [A-Z]?\d+\.", text):
                out.append("%CAPTION%" + self.caption(el, "Table"))
                i += 1
                continue
            if is_list:
                if not list_open:
                    out.append(r"\begin{itemize}")
                    list_open = True
                out.append(r"\item " + self.runs(el))
                i += 1
                continue
            out += [self.runs(el), ""]
            i += 1
        if list_open:
            out.append(r"\end{itemize}")
        return "\n".join(out)

    @staticmethod
    def cited_text(lines):
        return " ".join(lines)

    @staticmethod
    def reference_block(refs, body_text):
        keep, dropped = [], []
        for plain, latex in refs:
            surname = plain.split(",")[0].strip()
            year = re.search(r"\((\d{4})\)", plain).group(1)
            pattern = re.escape(surname) + r"[^()]{0,60}?\(?" + year
            (keep if re.search(pattern, body_text) else dropped).append(latex)
        Converter.dropped = dropped
        lines = [r"\begin{hangref}"] + [r"\item " + r for r in keep] + [r"\end{hangref}"]
        return lines


PREAMBLE = r"""\documentclass[12pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{times}  % Times New Roman
\renewcommand{\ttdefault}{cmtt}
\usepackage[margin=1in]{geometry}
\usepackage{setspace}
\usepackage{graphicx}
\usepackage{float}
\usepackage{booktabs}
\usepackage{array}
\usepackage[font=small,justification=justified,singlelinecheck=false]{caption}
\usepackage{textcomp}
\usepackage[hyphens]{url}
\usepackage{xcolor}
\usepackage[hidelinks]{hyperref}
\hypersetup{colorlinks=true,urlcolor=blue!60!black,linkcolor=black,citecolor=black,
  pdftitle={Where Can Siam Weed Grow in India?},pdfauthor={Shreyit Sinha}}

\DeclareUnicodeCharacter{2212}{\textminus}
\DeclareUnicodeCharacter{2265}{\ensuremath{\geq}}
\DeclareUnicodeCharacter{00B1}{\ensuremath{\pm}}
\DeclareUnicodeCharacter{00D7}{\ensuremath{\times}}
\DeclareUnicodeCharacter{2192}{\ensuremath{\rightarrow}}
\DeclareUnicodeCharacter{00B2}{\textsuperscript{2}}
\Urlmuskip=0mu plus 1mu
\urlstyle{same}

\setstretch{1.2}
\setlength{\parindent}{0pt}
\setlength{\parskip}{6pt}
\pagestyle{plain}
\let\olditemize\itemize\renewcommand{\itemize}{\olditemize\setlength{\itemsep}{2pt}\setlength{\topsep}{2pt}}
\captionsetup{skip=4pt}
\newenvironment{hangref}{\begin{list}{}{\setlength{\leftmargin}{0.5in}\setlength{\itemindent}{-0.5in}%
  \setlength{\itemsep}{3pt}\setlength{\parsep}{0pt}}\raggedright\small}{\end{list}}

\begin{document}
"""


def main():
    docx = Path(sys.argv[1])
    conv = Converter(docx)
    body = conv.convert()
    body = re.sub(r"\n{3,}", "\n\n", body)
    (OUT / "main.tex").write_text(PREAMBLE + body + "\n\\end{document}\n", encoding="utf-8")
    print(f"wrote {OUT / 'main.tex'}; {conv.fig_count} figures")
    print("references dropped (not cited):", [re.sub(r'\\[a-z]+\{|\}', '', d)[:60] for d in Converter.dropped])


if __name__ == "__main__":
    main()
