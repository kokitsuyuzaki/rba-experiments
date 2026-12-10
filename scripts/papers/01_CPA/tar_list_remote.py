"""List a remote (uncompressed) tar via HTTP Range requests, reading only headers.
Usage: python tar_list_remote.py URL > listing.tsv   (offset\tsize\ttype\tname)"""
import sys, urllib.request
URL = sys.argv[1]
def get(off, n):
    r = urllib.request.Request(URL, headers={"Range": f"bytes={off}-{off+n-1}", "User-Agent": "rba-client"})
    return urllib.request.urlopen(r, timeout=60).read()
off, longname = 0, None
while True:
    h = get(off, 512)
    if h == b"\0" * 512 or len(h) < 512: break
    name = h[0:100].rstrip(b"\0").decode(errors="replace")
    prefix = h[345:500].rstrip(b"\0").decode(errors="replace")
    if h[257:262] == b"ustar" and prefix: name = prefix + "/" + name
    sz = h[124:136]
    size = int.from_bytes(sz[1:], "big") if sz[0] & 0x80 else int(sz.rstrip(b"\0 ").strip() or b"0", 8)
    typ = chr(h[156]) if h[156] else "0"
    data_off = off + 512
    if typ == "L":
        longname = get(data_off, size).rstrip(b"\0").decode(errors="replace")
    elif typ == "x":
        pax = get(data_off, size).decode(errors="replace")
        for line in pax.splitlines():
            if " path=" in line: longname = line.split(" path=", 1)[1]
    else:
        if longname: name, longname = longname, None
        print(f"{data_off}\t{size}\t{typ}\t{name}", flush=True)
    off = data_off + ((size + 511) // 512) * 512
