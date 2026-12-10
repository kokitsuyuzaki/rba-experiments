"""Read Fig. 4a bar heights of SC-MAMBA2 bioRxiv v2 (p.6) from the vector graphics.
Usage: pdftocairo -svg -f 6 -l 6 v2.pdf p6.svg ; python read_fig4a.py p6.svg out.tsv
Bars are filled rectangles; y axis calibrated from the tick-label positions of the 'Average' panel
(0.2 .. 1.0); axes box bottom (= 0.2) and top (= 1.0) taken from the axes background rectangle."""
import re, sys
import pandas as pd
svg = open(sys.argv[1]).read()
COL = {"52.941895%, 80.784607%, 92.156982%": "GEARS", "96.078491%, 87.059021%, 70.196533%": "scFoundation",
       "12.548828%, 69.804382%, 66.667175%": "scGPT", "94.117737%, 50.196838%, 50.196838%": "SC-MAMBA2"}
rect = re.compile(r'fill="rgb\(([^)]*)\)"[^>]*d="M ([\d.]+) ([\d.]+) L ([\d.]+) ([\d.]+) L ([\d.]+) ([\d.]+) L ([\d.]+) ([\d.]+) Z')
bars, axes = [], []
for m in rect.finditer(svg):
    c = m.group(1); xs = [float(m.group(i)) for i in (2, 4, 6, 8)]; ys = [float(m.group(i)) for i in (3, 5, 7, 9)]
    if c in COL and 320 < min(ys) < 372 and max(xs) < 600:
        bars.append({"method": COL[c], "x0": min(xs), "x1": max(xs), "ytop": min(ys), "ybot": max(ys)})
    if c == "100%, 100%, 100%" and 320 < min(ys) < 330 and 360 < max(ys) < 375:
        axes.append((min(xs), max(xs), min(ys), max(ys)))
axes = sorted(set(axes))
print("axes boxes:", axes)
Y0, Y1 = axes[0][3], axes[0][2]          # y of 0.2 and 1.0 (all panels share these: checked below)
assert all(abs(a[3] - Y0) < 1e-3 and abs(a[2] - Y1) < 1e-3 for a in axes)
scale = (Y0 - Y1) / 0.8
b = pd.DataFrame(bars)
b = b[b.x1 - b.x0 < 6].sort_values("x0").reset_index(drop=True)   # exclude legend patches (wider)
b["value"] = 0.2 + (Y0 - b.ytop) / scale
panels = ["Average", "Seen0", "Seen1", "Seen2", "Single Unseen"]
b["panel"] = [panels[sum(x >= a[0] for a in axes) - 1] for x in b.x0]
b["metric"] = ""
for p, g in b.groupby("panel"):
    xs = sorted(g.x0); mid = (xs[3] + xs[4]) / 2
    b.loc[g.index, "metric"] = ["pearson_delta" if x < mid else "pearson_delta_de" for x in g.x0]
b["value"] = b.value.round(4)
b[["panel", "metric", "method", "value", "ytop"]].to_csv(sys.argv[2], sep="\t", index=False)
print(b.pivot_table(index=["panel", "metric"], columns="method", values="value").round(3))
print("scale pt per 1.0:", scale, "n bars", len(b))
