import struct, sys
p = sys.argv[1]
d = open(p, "rb").read()
assert d[:4] == b"MDMP", d[:4]
sig, ver, nstreams, dirrva = struct.unpack_from("<IIII", d, 0)
print("streams", nstreams, "dir", hex(dirrva))
streams = {}
for i in range(nstreams):
    st, sz, rva = struct.unpack_from("<III", d, dirrva + 12*i)
    streams.setdefault(st, []).append((sz, rva))
print("types", sorted(streams.keys()))

# Exception stream = 6
sz, rva = streams[6][0]
tid, align = struct.unpack_from("<II", d, rva)
print("crash thread", tid)
# ExceptionRecord at rva+8
er = rva + 8
code, flags = struct.unpack_from("<II", d, er)
rec, addr = struct.unpack_from("<QQ", d, er + 8)
nparams, unused = struct.unpack_from("<II", d, er + 24)
params = struct.unpack_from("<15Q", d, er + 32)
print("ExceptionCode 0x%08x flags 0x%x addr 0x%x nparams %d" % (code, flags, addr, nparams))
print("params", [hex(x) for x in params[:nparams]])

# ThreadContext descriptor at er + 32 + 120 = er+152
ctxsz, ctxrva = struct.unpack_from("<II", d, er + 152)
print("ctx size", ctxsz, "rva", hex(ctxrva))
ctx = d[ctxrva:ctxrva+ctxsz]
regs = ["Rax","Rcx","Rdx","Rbx","Rsp","Rbp","Rsi","Rdi","R8","R9","R10","R11","R12","R13","R14","R15","Rip"]
for i, name in enumerate(regs):
    val = struct.unpack_from("<Q", ctx, 0x78 + 8*i)[0]
    print("%4s = 0x%016x" % (name, val))

# module list = 4
if 4 in streams:
    sz, rva = streams[4][0]
    n = struct.unpack_from("<I", d, rva)[0]
    mods = []
    for i in range(n):
        base = rva + 4 + 108*i
        b = struct.unpack_from("<Q", d, base)[0]
        szm = struct.unpack_from("<I", d, base + 8)[0]
        nrva = struct.unpack_from("<I", d, base + 20)[0]
        ln = struct.unpack_from("<I", d, nrva)[0]
        nm = d[nrva+4:nrva+4+ln].decode("utf-16-le", "replace")
        mods.append((b, szm, nm))
    print("--- which module ---")
    for rn, rv in [("Rip", struct.unpack_from("<Q", ctx, 0xF8)[0]),
                   ("Rsp", struct.unpack_from("<Q", ctx, 0x98)[0])]:
        for b, szm, nm in mods:
            if b <= rv < b + szm:
                print(rn, hex(rv), "->", nm.split("\\")[-1], "+", hex(rv - b))
                break
        else:
            print(rn, hex(rv), "-> <unknown>")
    # dump stack qwords if we can find memory
    rsp = struct.unpack_from("<Q", ctx, 0x98)[0]
    print("--- stack @ rsp ---")
    if 5 in streams:  # MemoryList
        sz, rva = streams[5][0]
        cnt = struct.unpack_from("<I", d, rva)[0]
        print("memory ranges", cnt)
        found = None
        for i in range(cnt):
            sb = rva + 4 + 16*i
            start, size, mrva = struct.unpack_from("<QII", d, sb)
            if start <= rsp < start + size:
                found = (start, size, mrva); break
        if found:
            start, size, mrva = found
            off = rsp - start
            for k in range(24):
                v = struct.unpack_from("<Q", d, mrva + off + 8*k)[0]
                tag = ""
                for b, szm, nm in mods:
                    if b <= v < b + szm:
                        tag = nm.split("\\")[-1] + "+" + hex(v-b); break
                print("  [rsp+%02x] 0x%016x %s" % (8*k, v, tag))
