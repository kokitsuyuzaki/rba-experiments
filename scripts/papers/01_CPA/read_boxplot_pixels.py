"""Read seaborn box-plot statistics (whisker low/high, Q1, median, Q3) from a PNG by pixel analysis.
Calibration: two gridline rows with known values. Boxes found as saturated colour spans; box edges /
median / whisker caps are dark (#3f3f3f) lines. Usage: python read_boxplot_pixels.py PNG y1 v1 y0 v0 [x_lo]"""
import sys; from PIL import Image; import numpy as np
def runs(m):
    r=[];s=None
    for i,v in enumerate(m):
        if v and s is None: s=i
        if (not v) and s is not None: r.append((s,i-1)); s=None
    if s is not None: r.append((s,len(m)-1))
    return r
f=sys.argv[1]; y1,v1,y0,v0=map(float,sys.argv[2:6]); x_lo=int(sys.argv[6]) if len(sys.argv)>6 else 140
im=np.asarray(Image.open(f).convert("RGB")).astype(int); H,W,_=im.shape
val=lambda y: v0+(y-y0)*(v1-v0)/(y1-y0)
sat=(im.max(2)-im.min(2))>60; dark=im.sum(2)<300
# box columns: columns whose dark pixels include a long horizontal run (box edges). Use saturated spans in plotting area
colmask=sat[30:H-80].sum(0)>0; colmask[:x_lo]=False
print("file\tbox_x\tcolor\twhisker_low\tQ1\tmedian\tQ3\twhisker_high")
for a,b in runs(colmask):
    if b-a<15: continue
    c=(a+b)//2
    ys=np.where(sat[:,c])[0]
    # colored fill may be split by median line
    top,bot=ys.min(),ys.max()
    # edges: dark rows just above top and below bot
    # whisker: continuous dark run in column c going up from top-1 edge
    y=top-1
    while y>0 and dark[y,c]: y-=1          # box top edge
    while y>0 and dark[y,c]: y-=1
    yy=y
    while yy>0 and dark[yy,c]: yy-=1
    # follow whisker line up
    w=top-1
    while w>0 and dark[w,c]: w-=1
    whi=w+1
    w=bot+1
    while w<H-1 and dark[w,c]: w+=1
    wlo=w-1
    inside=[(s+e)/2 for s,e in runs(dark[top:bot+1,c]) ]
    med=val(top+inside[0]) if inside else float('nan')
    # box edge lines centre approx top-1.5, bot+1.5 (2-3px lines)
    q3=val(top-1.5); q1=val(bot+1.5)
    color=tuple(im[ys[0],c])
    print(f"{f}\t{a}-{b}\t{color}\t{val(wlo):.4f}\t{q1:.4f}\t{med:.4f}\t{q3:.4f}\t{val(whi):.4f}")
