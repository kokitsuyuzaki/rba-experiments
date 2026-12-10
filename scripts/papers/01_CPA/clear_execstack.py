"""Clear the PF_X flag of PT_GNU_STACK in ELF64 shared objects (equivalent to `execstack -c` /
`patchelf --clear-execstack`). Needed because torch 1.10 wheels request an executable stack, which the
host glibc/kernel (Linux 7.0) refuses ("cannot enable executable stack"). Usage: python clear_execstack.py FILE..."""
import struct, sys
PT_GNU_STACK, PF_X = 0x6474e551, 0x1
for path in sys.argv[1:]:
    with open(path, "r+b") as f:
        h = f.read(64)
        if h[:4] != b"\x7fELF" or h[4] != 2: continue
        e_phoff = struct.unpack_from("<Q", h, 0x20)[0]; e_phentsize, e_phnum = struct.unpack_from("<HH", h, 0x36)
        for i in range(e_phnum):
            off = e_phoff + i * e_phentsize; f.seek(off); ph = f.read(8)
            p_type, p_flags = struct.unpack("<II", ph)
            if p_type == PT_GNU_STACK and p_flags & PF_X:
                f.seek(off + 4); f.write(struct.pack("<I", p_flags & ~PF_X)); print("cleared", path)
