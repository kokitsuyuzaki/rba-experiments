#!/usr/bin/env bash
# Build manuscript.docx and manuscript.pdf from manuscript.md, with the main figures placed in the
# Results text at the points marked by "<!-- FIGURE N -->".
#
#   bash scripts/phase7/build_manuscript.sh
#
# Pandoc and a TeX engine live in the rba-doc conda environment. The markdown source stays the
# single master copy: the Word and PDF files are generated, never edited by hand.
#
# Phase 7e changes:
#   - figures are placed inline at the markers instead of being appended after the references;
#   - captions still come from figure_legends.md, so that file remains the single source of captions;
#   - the Typst preamble makes figures and tables breakable across pages, which is what stopped
#     Table 4 and the long figure captions from being clipped.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DOC="/data/conda/envs/rba-doc/bin"
MS="$ROOT/manuscript"
BUILD="$MS/.build"

mkdir -p "$BUILD"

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

for n in "123456":
    png = ms / "figures" / f"fig{n}.png"
    if not png.exists():
        raise SystemExit(f"missing {png}")
    marker = f"<!-- FIGURE {n} -->"
    if text.count(marker) != 1:
        raise SystemExit(f"{marker} appears {text.count(marker)} times in manuscript.md, expected 1")
    if n not in caps:
        raise SystemExit(f"no caption for figure {n} in figure_legends.md")
    text = text.replace(marker, f"![{caps[n]}]({png}){{width=100%}}")

# Bibliography last: pandoc puts it wherever the #refs div sits.
out = "\n".join([text.rstrip(), "", "# References", "", "::: {#refs}", ":::", ""])
(build / "manuscript_with_figures.md").write_text(out)
print(f"prepared {build / 'manuscript_with_figures.md'}")
PY

# Typst preamble. Pandoc wraps every table and every image in #figure(...), and a figure's block is
# not breakable by default: a figure taller than the remaining space is clipped rather than split.
# That is what cut off Table 4 (items 9-15 printed on top of one another) and the ends of the long
# figure captions. Making the blocks breakable fixes both.
cat > "$BUILD/preamble.typ" <<'TYP'
// Figures and tables must be able to split across a page boundary: a block taller than the space
// left on the page is overprinted, not moved, which is what once cut off the end of Table 4 and of
// the long figure captions. Pandoc emits a table.header row, so Typst repeats the column headings
// on the continuation page. Making tables unbreakable instead was tried and reinstated the Table 4
// overprint, because that table is taller than one page.
#show figure: set block(breakable: true)
#set table(inset: 5pt)
// Ragged-right inside table cells: justification in a narrow column opens large gaps.
#show table: set par(justify: false)
#show figure.caption: set text(size: 0.9em)
#show figure.caption: set par(justify: true, leading: 0.55em)
// Inline code such as `rank_genes_groups_cov_all[:20]` is one unbreakable atom and overflowed its
// table column, printing on top of the neighbouring cell. Insert zero-width break opportunities so
// it can wrap. The glyphs themselves are unchanged.
#show raw.where(block: false): it => {
  show "_": "_" + sym.zws
  show "[": sym.zws + "["
  show ".": "." + sym.zws
  show "/": "/" + sym.zws
  it
}
TYP

cd "$MS"

COMMON=(
  --from=markdown+tex_math_dollars+pipe_tables+raw_tex
  --citeproc
  --bibliography=references.bib
  # Genome Biology uses Springer NLM/Vancouver, numeric, bracketed in-text citations. Its own
  # entry in the CSL repository (csl/genome-biology.csl) is a dependent style, and pandoc's
  # citeproc does not resolve a dependent style's parent, so the parent is passed directly.
  --csl=csl/springer-vancouver-brackets.csl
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
  --include-in-header="$BUILD/preamble.typ" \
  -V margin.x=22mm -V margin.y=22mm \
  -V fontsize=10pt \
  -o "$MS/manuscript.pdf" \
  "$BUILD/manuscript_with_figures.md"

# Supplementary Methods carries 15 citations of its own (ridge regression, the bootstrap, Holm,
# TOST, the software stack, the published TxPert) that appear in no other document. Until Phase 7e
# it was never rendered, so those citations existed only as raw "[@key]" markdown and never resolved
# into a reference list. Build it, with its own bibliography.
echo "--- supplementary methods pdf"
PATH="$DOC:$PATH" "$DOC/pandoc" "${COMMON[@]}" \
  --pdf-engine=typst \
  --include-in-header="$BUILD/preamble.typ" \
  --metadata=title="Supplementary Methods" \
  -V margin.x=22mm -V margin.y=22mm \
  -V fontsize=10pt \
  -o "$MS/supplementary_methods.pdf" \
  <(cat "$MS/supplementary_methods.md"; printf '\n\n# References\n\n::: {#refs}\n:::\n')

ls -la "$MS/manuscript.docx" "$MS/manuscript.pdf" "$MS/supplementary_methods.pdf"
