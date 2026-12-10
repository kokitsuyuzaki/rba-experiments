"""Digitize bar heights from the authors' saved Plot.ipynb PNG outputs (Fig. 5b/5c source cells).
Pixel-based: y-axis calibrated from tick marks (black short horizontal lines left of the spine),
bar tops = first non-white/non-black coloured row in each bar column. Result is a *figure reading*.
Usage: python digitize_bars.py <png> <tick_values comma sep, bottom->top> """
import sys, numpy as np
from PIL import Image
png, ticks = sys.argv[1], [float(t) for t in sys.argv[2].split(',')]
a = np.asarray(Image.open(png).convert('RGB')).astype(int)
H, W, _ = a.shape
dark = (a.sum(2) < 200)
# spine: column with longest dark vertical run in left half
col_counts = dark[:, :W // 2].sum(0); spine = int(col_counts.argmax())
# tick marks: dark pixels in columns spine-5..spine-2
tick_rows = np.where(dark[:, spine - 5:spine - 1].sum(1) >= 3)[0]
groups = np.split(tick_rows, np.where(np.diff(tick_rows) > 1)[0] + 1)
tick_y = [g.mean() for g in groups if len(g)]
tick_y = sorted(tick_y, reverse=True)  # bottom first
assert len(tick_y) == len(ticks), (tick_y, ticks)
slope, icpt = np.polyfit(tick_y, ticks, 1)
for name, coloured in [('red(scFoundation)', a[:, :, 0] - a[:, :, 2] > 40), ('blue(Baseline)', a[:, :, 2] - a[:, :, 0] > 40)]:
    coloured[:, int(W * 0.66):] = False; coloured[:, :spine + 2] = False
    cols = np.where(coloured.any(0))[0]
    runs = np.split(cols, np.where(np.diff(cols) > 1)[0] + 1)
    for r in runs:
        if len(r) < 5: continue
        c = int(r.mean()); rows = np.where(coloured[:, c])[0]
        top = rows.min(); rgb = a[top + 2, c]
        print(f"{name}\tx={c}\twidth={len(r)}\trgb={tuple(rgb)}\ttop_px={top}\tvalue={slope * (top - 0.5) + icpt:.4f}")
print(f"calib: spine={spine} ticks_px={['%.1f'%t for t in tick_y]} resid={np.ptp(np.polyval([slope,icpt],tick_y)-ticks):.2e}")
