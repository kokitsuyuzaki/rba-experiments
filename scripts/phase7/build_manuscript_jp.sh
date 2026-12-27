#!/usr/bin/env bash
# Build manuscript_jp.pdf — the Japanese reading edition of the manuscript.
#
#   bash scripts/phase7/build_manuscript_jp.sh
#
# The English manuscript.md is the version of record. manuscript_jp.md is a translation of it kept
# in step by hand: body text, tables and figure captions are Japanese; the figures themselves, the
# method names, the code identifiers, the symbols and the reference list stay in English, and every
# number, denominator and figure/table number is identical to the English version.
#
# Fonts. Typst needs a CJK font, and the conda rba-doc environment ships none. The build looks for
# one under $RBA_FONT_DIR (default /data/rba/fonts). Noto Sans JP (SIL Open Font License) is what
# this project uses; it is NOT committed to the repository, because the repository holds no large
# binaries (CLAUDE.md section 4). To recreate it on a fresh machine, put any OTF/TTF with Japanese
# coverage in that directory, or copy the copy that ships inside the Pillow package's test data:
#
#   mkdir -p /data/rba/fonts
#   find /data/conda/pkgs -name 'NotoSansJP-Regular.otf' -exec cp {} /data/rba/fonts/ \;
#
# Only the Regular weight is available, so bold is simulated with a hairline stroke; that is a
# reading-copy compromise and is recorded in docs/phase7/manuscript_layout_report.md.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DOC="/data/conda/envs/rba-doc/bin"
MS="$ROOT/manuscript"
BUILD="$MS/.build"
FONT_DIR="${RBA_FONT_DIR:-/data/rba/fonts}"

mkdir -p "$BUILD"

# `ls a b` exits non-zero when either glob misses, even if the other matched, so count the files
# instead of trusting ls's status.
if [ "$(find "$FONT_DIR" -maxdepth 1 \( -name '*.otf' -o -name '*.ttf' -o -name '*.ttc' \) 2>/dev/null | wc -l)" -eq 0 ]; then
  echo "中止: 日本語フォントが $FONT_DIR に無い。スクリプト冒頭のコメントに入手方法がある。" >&2
  exit 1
fi
if ! PATH="$DOC:$PATH" typst fonts --font-path "$FONT_DIR" 2>/dev/null | grep -qi "noto sans jp\|noto serif jp\|source han\|ipa\|gothic"; then
  echo "警告: $FONT_DIR に日本語フォントらしきものが見つからない。組版が豆腐になる可能性がある。" >&2
fi

/data/conda/envs/rba-additive/bin/python - "$MS" "$BUILD" <<'PY'
import re
import sys
from pathlib import Path

ms, build = Path(sys.argv[1]), Path(sys.argv[2])
text = (ms / "manuscript_jp.md").read_text()
legends = (ms / "figure_legends_jp.md").read_text()

# The Japanese legend file keeps the English "## Figure N" headings so that this split still works.
caps = {}
for block in legends.split("## Figure ")[1:]:
    n = block.split("\n", 1)[0].strip()
    body = block.split("\n", 1)[1].strip()
    body = body.split("\n---")[0].strip()
    body = re.sub(r"\s+", " ", body.replace("**", "").replace("*", ""))
    caps[n] = re.sub(rf"^Figure {n}\s*[|｜]\s*", "", body)

for n in "123456":
    png = ms / "figures" / f"fig{n}.png"
    if not png.exists():
        raise SystemExit(f"missing {png}")
    marker = f"<!-- FIGURE {n} -->"
    if text.count(marker) != 1:
        raise SystemExit(f"{marker} appears {text.count(marker)} times in manuscript_jp.md, expected 1")
    if n not in caps:
        raise SystemExit(f"no caption for figure {n} in figure_legends_jp.md")
    # Pandoc only makes an image into a captioned figure when it stands alone in its paragraph.
    # If the next line is a heading with no blank line between, the caption is silently dropped —
    # which is how figures 2 and 3 first came out captionless here. Force the blank lines.
    text = text.replace(marker, f"\n![{caps[n]}]({png}){{width=100%}}\n")

out = "\n".join([text.rstrip(), "", "# 参考文献", "", "::: {#refs}", ":::", ""])
(build / "manuscript_jp_with_figures.md").write_text(out)
print(f"prepared {build / 'manuscript_jp_with_figures.md'}")
PY

# Same layout rules as the English build, plus the Japanese font and line-breaking.
cat > "$BUILD/preamble_jp.typ" <<'TYP'
#set text(font: ("Noto Sans JP", "DejaVu Sans"), lang: "ja")
#set par(justify: true)
#show figure: set block(breakable: true)
#set table(inset: 5pt)
#show table: set par(justify: false)
#show figure.caption: set text(size: 0.9em)
#show figure.caption: set par(justify: true, leading: 0.55em)
// Only the Regular weight of the Japanese font is available, so bold would otherwise be
// indistinguishable from body text. A hairline stroke stands in for it.
#show strong: set text(stroke: 0.022em)
// Inline code is one unbreakable atom and overflows narrow table columns; give it break points.
#show raw.where(block: false): it => {
  show "_": "_" + sym.zws
  show "[": sym.zws + "["
  show ".": "." + sym.zws
  show "/": "/" + sym.zws
  it
}
TYP

cd "$MS"

echo "--- pdf (ja)"
PATH="$DOC:$PATH" "$DOC/pandoc" \
  --from=markdown+tex_math_dollars+pipe_tables+raw_tex \
  --citeproc \
  --bibliography=references.bib \
  --csl=csl/springer-vancouver-brackets.csl \
  --metadata=link-citations:true \
  --metadata=lang:ja \
  --resource-path="$MS" \
  --pdf-engine=typst \
  --pdf-engine-opt=--font-path --pdf-engine-opt="$FONT_DIR" \
  --include-in-header="$BUILD/preamble_jp.typ" \
  -V margin.x=22mm -V margin.y=22mm \
  -V fontsize=10pt \
  -o "$MS/manuscript_jp.pdf" \
  "$BUILD/manuscript_jp_with_figures.md"

ls -la "$MS/manuscript_jp.pdf"
