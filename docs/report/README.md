# India report files

- `latex/main.tex` and `latex/main.pdf`: canonical source and PDF, taken from the
  latest existing LaTeX revision during repository cleanup. The report text was
  not rewritten as part of the cleanup.
- `latex/figures/`: figure assets required by the LaTeX source.
- `Shreyit_m2024bsass027_Chromolaena_odorata.docx`: existing Word version.
- `references.md`: existing reference notes.
- `build_report.js`: existing Word-report generator; requires Node.js and the
  `docx` npm package. These are separate report-building tools, not Python model dependencies.
- `latex/docx_to_latex.py`: existing converter; requires `lxml`. Converting Word
  again overwrites `main.tex` and may not preserve manual LaTeX layout edits.

To rebuild the current LaTeX source, from `docs/report/latex/`, run
`pdflatex main.tex` twice with a TeX installation. Use
[assignment.md](../../assignment.md) to check the required submission filename,
word count, font and citations. A PDF being present does not establish that all
submission requirements have been checked.

Earlier report revisions and generic templates were moved outside the working
repository during cleanup; the current India sources and the existing local
`submission/` bundle were retained.
