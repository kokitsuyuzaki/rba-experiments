#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Write manuscript/supplementary_tables.xlsx, one sheet per Supplementary Table.

    /data/conda/envs/rba-additive/bin/python scripts/phase7/build_supplementary_tables_xlsx.py

The workbook is a convenience copy. The authoritative files are the TSVs in
manuscript/tables/, which are themselves byte-for-byte copies of the analysis outputs; none of
them is deleted because this workbook exists. Sheet "Index" lists every table with its source
path, so a reader can go from a sheet back to the analysis that produced it.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[2]
TBL = ROOT / "manuscript" / "tables"
OUT = ROOT / "manuscript" / "supplementary_tables.xlsx"

MAX_WIDTH = 60  # characters; long free-text cells stay readable without stretching the sheet


def main() -> int:
    idx = pd.read_csv(TBL / "supplementary_tables_index.tsv", sep="\t")
    sheets: list[tuple[str, pd.DataFrame]] = []

    front = idx.copy()
    front.insert(0, "sheet", "S" + front["table"].str.removeprefix("S"))
    sheets.append(("Index", front[["table", "title", "rows", "source"]]))

    for _, r in idx.iterrows():
        path = TBL / f"table_{r['table']}.tsv"
        if not path.exists():
            print(f"MISSING {path}")
            return 1
        sheets.append((r["table"], pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False)))

    with pd.ExcelWriter(OUT, engine="openpyxl") as xl:
        for name, df in sheets:
            df.to_excel(xl, sheet_name=name[:31], index=False)
            ws = xl.sheets[name[:31]]
            ws.freeze_panes = "A2"
            for cell in ws[1]:
                cell.font = Font(bold=True)
                cell.alignment = Alignment(vertical="top", wrap_text=True)
            for j, col in enumerate(df.columns, start=1):
                longest = max([len(str(col))] + [len(str(v)) for v in df[col].head(400)])
                ws.column_dimensions[get_column_letter(j)].width = min(longest + 2, MAX_WIDTH)

    print(f"wrote {OUT.relative_to(ROOT)} ({len(sheets)} sheets, {OUT.stat().st_size/1e3:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
