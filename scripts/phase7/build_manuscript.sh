#!/usr/bin/env bash
# Build manuscript.docx and manuscript.pdf from manuscript.md, with the main figures inserted.
#
#   bash scripts/phase7/build_manuscript.sh
#
# Pandoc and a TeX engine live in the rba-doc conda environment. The markdown source stays the
# single master copy: the Word and PDF files are generated, never edited by hand.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DOC="/data/conda/envs/rba-doc/bin"
MS="$ROOT/manuscript"
BUILD="$MS/.build"

mkdir -p "$BUILD"

# The markdown has no figure images in it: the figures belong at the end of a submitted
# manuscript, after the references. Build a copy with a figure section appended, so the author
# can read the text and look at the figures in one file.
/data/conda/envs/rba-additive/bin/python - "$MS" "$BUILD" <<'PY'
import re
import sys
from pathlib import Path

ms, build = Path(sys.argv[1]), Path(sys.argv[2])
text = (ms / "manuscript.md").read_text()
legends = (ms / "figure_legends.md").read_text()

# One caption per figure, as plain text, from figure_legends.md.
caps = {}
for block in legends.split("## Figure ")[1:]:
    n = block.split("\n", 1)[0].strip()
    body = block.split("\n", 1)[1].strip()
    body = body.split("\n---")[0].strip()
    body = re.sub(r"\s+", " ", body.replace("**", "").replace("*", ""))
    # pandoc prefixes "Figure N:" itself, so drop our own "Figure N |" lead-in
    caps[n] = re.sub(rf"^Figure {n}\s*\|\s*", "", body)

# Bibliography before the figures: pandoc puts it wherever the #refs div sits.
parts = [text.rstrip(), "", "# References", "", "::: {#refs}", ":::", "",
         "# Figures", ""]
for n in "123456":
    png = ms / "figures" / f"fig{n}.png"
    if not png.exists():
        raise SystemExit(f"missing {png}")
    parts += [
        f"![{caps.get(n, '')}]({png}){{width=100%}}",
        "",
        "\\newpage",
        "",
    ]
(build / "manuscript_with_figures.md").write_text("\n".join(parts))
print(f"prepared {build / 'manuscript_with_figures.md'}")
PY

cd "$MS"

COMMON=(
  --from=markdown+tex_math_dollars+pipe_tables+raw_tex
  --citeproc
  --bibliography=references.bib
  --metadata=link-citations:true
  --resource-path="$MS"
)

echo "--- docx"
"$DOC/pandoc" "${COMMON[@]}" \
  --toc --toc-depth=2 \
  -o "$MS/manuscript.docx" \
  "$BUILD/manuscript_with_figures.md"

echo "--- pdf"
# Typst rather than LaTeX: the conda texlive-core package in this environment cannot build its
# format files, and typst needs no package downloads at build time.
PATH="$DOC:$PATH" "$DOC/pandoc" "${COMMON[@]}" \
  --pdf-engine=typst \
  -V margin.x=22mm -V margin.y=22mm \
  -V fontsize=10pt \
  -o "$MS/manuscript.pdf" \
  "$BUILD/manuscript_with_figures.md"

ls -la "$MS/manuscript.docx" "$MS/manuscript.pdf"
