#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Refresh manuscript/tables/table_S*.tsv from the tables that produced them.

Each Supplementary Table is a byte-for-byte copy of a file under results/ or docs/, so that
nothing is ever retyped. Whenever a source table is regenerated, run this to re-copy:

    /data/conda/envs/rba-additive/bin/python scripts/phase7/sync_supplementary_tables.py

`tests/test_phase6.py::test44` compares the bytes and fails if this was not run.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TBL = ROOT / "manuscript" / "tables"
INDEX = TBL / "supplementary_tables_index.tsv"


def main() -> int:
    idx = pd.read_csv(INDEX, sep="\t")
    changed, missing = [], []
    for _, r in idx.iterrows():
        src, dst = ROOT / r["source"], TBL / f"table_{r['table']}.tsv"
        if not src.exists():
            missing.append(f"{r['table']}: {r['source']}")
            continue
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
            changed.append(r["table"])
        idx.loc[idx["table"] == r["table"], "rows"] = sum(1 for _ in dst.open()) - 1

    if missing:
        print("MISSING SOURCES (nothing written for these):")
        for m in missing:
            print("  ", m)
        return 1

    idx.to_csv(INDEX, sep="\t", index=False)
    on_disk = {p.stem.removeprefix("table_") for p in TBL.glob("table_*.tsv")}
    extra = on_disk - set(idx["table"])
    if extra:
        print(f"WARNING: not listed in the index: {sorted(extra)}")
    print(f"{len(idx)} supplementary tables; refreshed: {changed or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
