#!/usr/bin/env python3
"""Explore and re-theme YOUR OWN PS2 BIOS dump (tested layout: v2.00 USA, 2004-06-14)."""
import argparse, hashlib, pathlib, struct

KNOWN_MD5 = "d333558cc14561c1fdc334c75d5f37b7"
OSD_OFFSET, OSD_SIZE = 0x80 + 0xD80, 358742  # packed menu inside OSDSYS

def romdir(blob):
    """Yield (name, offset, size) for every entry of a ROMDIR image."""
    p, off = blob.find(b"RESET\0\0\0\0\0"), 0
    if p < 0:
        raise ValueError("no ROMDIR found")
    while blob[p]:
        name = blob[p:p+10].rstrip(b"\0").decode("latin1")
        size = struct.unpack_from("<I", blob, p + 12)[0]
        yield name, off, size
        off += (size + 15) & ~15
        p += 16

def unpack(src):
    size = struct.unpack_from("<I", src)[0]
    if not 0 < size < 8 << 20:
        raise ValueError("not a packed block")
    out, p, left = bytearray(), 4, 0
    while len(out) < size:
        if not left:
            desc = int.from_bytes(src[p:p+4], "big"); p += 4
            n = desc & 3; shift, mask, left = 14 - n, 0x3FFF >> n, 30
        if desc & 0x80000000:
            h = int.from_bytes(src[p:p+2], "big"); p += 2
            back = (h & mask) + 1
            if back > len(out):
                raise ValueError("bad back-reference")
            for _ in range((h >> shift) + 3):
                out.append(out[-back])
        else:
            out.append(src[p]); p += 1
        desc = (desc << 1) & 0xFFFFFFFF
        left -= 1
    return bytes(out[:size])

def pack(s):
    end, out, i, ins, seen = len(s), bytearray(struct.pack("<I", len(s))), 0, 0, {}
    while i < end:
        options = []
        for n in range(4):
            shift = 14 - n
            max_back, max_len = (0x3FFF >> n) + 1, (0xFFFF >> shift) + 3
            p, tokens, cost = i, [], 4
            for _ in range(30):
                if p >= end:
                    break
                while ins < p:
                    seen.setdefault(s[ins:ins+3], []).append(ins); ins += 1
                best = back = 0
                for q in reversed(seen.get(s[p:p+3], ())):
                    if q >= p:
                        continue
                    if p - q > max_back:
                        break
                    k = 0
                    while k < max_len and p + k < end and s[q+k] == s[p+k]:
                        k += 1
                    if k > best:
                        best, back = k, p - q
                        if k == max_len:
                            break
                if best >= 3:
                    tokens.append((True, (best - 3) << shift | (back - 1))); p += best; cost += 2
                else:
                    tokens.append((False, s[p])); p += 1; cost += 1
            options.append(((p - i) / cost, n, tokens, p))
        _, n, tokens, i = max(options, key=lambda o: o[0])
        desc = n
        for k, (match, _) in enumerate(tokens):
            desc |= match << (31 - k)
        out += desc.to_bytes(4, "big")
        for match, v in tokens:
            out += v.to_bytes(2, "big") if match else bytes([v])
    return bytes(out)

THEMES = {
    "crystal": dict(fog=(.25,.55,1), glow=(.2,.8,1), flare=(.6,.85,1), ref=(.45,.75,1), wall=(.3,.5,.85), icon=(.5,.78,1)),
    "eclipse": dict(fog=(.65,.1,1), glow=(1,.1,.5), flare=(1,.2,.25), ref=(1,.25,.6), wall=(.6,.2,.9), icon=(1,.72,.2)),
}

def tint_tim(data, color):
    a = bytearray(data)
    for i in range(24, len(a) - 1, 2):
        v = a[i] | a[i+1] << 8
        lum = max(v & 31, v >> 5 & 31, v >> 10 & 31)
        r, g, b = (int(lum * c) for c in color)
        struct.pack_into("<H", a, i, v & 0x8000 | r | g << 5 | b << 10)
    return bytes(a)

def tint_icon(data, color):
    a = bytearray(data)
    _, shapes, _, _, verts = struct.unpack_from("<5I", a)
    for k in range(verts):
        p = 20 + k * (shapes * 8 + 16) + shapes * 8 + 12
        for j, c in enumerate(color):
            a[p+j] = int(a[p+j] * c)
    return bytes(a)

def title_texture(line1, line2, font_path):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(font_path, 26) if font_path else ImageFont.load_default(26)
    img = Image.new("L", (512, 64), 0)
    draw = ImageDraw.Draw(img)
    draw.text((8, 1), line1, 255, font)
    draw.text((8, 33), line2, 255, font)
    return img.tobytes()

def entries(rom):
    return {n: (o, s) for n, o, s in romdir(rom)}

def theme(rom, args):
    colors, out, top = THEMES[args.theme], bytearray(rom), entries(rom)
    for container in ("TEXIMAGE", "ICOIMAGE"):
        base, size = top[container]
        for name, off, length in romdir(rom[base:base+size]):
            if container == "ICOIMAGE" and name.startswith("ICOB"):
                edit = lambda d: tint_icon(d, colors["icon"])
            elif name == "TEXOSCE":
                edit = lambda d: title_texture(args.line1, args.line2, args.font)
            elif name.startswith("TEXOFOG"):
                key = "glow" if name[-1] in "24" else "fog"
                edit = lambda d: tint_tim(d, colors[key])
            elif name in ("TEXOFLAR", "TEXOREF", "TEXOWAL0"):
                key = {"TEXOFLAR": "flare", "TEXOREF": "ref", "TEXOWAL0": "wall"}[name]
                edit = lambda d: tint_tim(d, colors[key])
            else:
                continue
            start = base + off
            new = edit(unpack(rom[start:start+length]))
            packed = pack(new)
            if len(packed) > length:
                print(f"skipped {name}: needs {len(packed)} bytes, has {length}")
                continue
            assert unpack(packed) == new
            out[start:start+length] = packed.ljust(length, b"\0")
    assert len(out) == len(rom)
    return bytes(out)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["list", "extract", "theme"])
    ap.add_argument("bios")
    ap.add_argument("-o", "--out", default="out")
    ap.add_argument("--theme", choices=THEMES, default="crystal")
    ap.add_argument("--line1", default="PLAYSTATION 2")
    ap.add_argument("--line2", default="SYSTEM BIOS REWORKED")
    ap.add_argument("--font", help="path to a .ttf file")
    args = ap.parse_args()
    rom = pathlib.Path(args.bios).read_bytes()
    if hashlib.md5(rom).hexdigest() != KNOWN_MD5:
        print("warning: untested BIOS version")
    if args.command == "list":
        for n, o, s in romdir(rom):
            print(f"{n:10} 0x{o:06x} {s}")
    elif args.command == "theme":
        target = pathlib.Path(args.out if args.out != "out" else "themed.bin")
        target.write_bytes(theme(rom, args))
        print("wrote", target)
    else:
        dest, top = pathlib.Path(args.out), entries(rom)
        dest.mkdir(exist_ok=True)
        for cont in ("TEXIMAGE", "ICOIMAGE", "FNTIMAGE", "SNDIMAGE"):
            base, size = top[cont]
            blob = rom[base:base+size]
            for n, o, s in romdir(blob):
                if n.startswith(("TEX", "ICO", "FNT", "SND")):
                    (dest / n).write_bytes(unpack(blob[o:o+s]))
        base = top["OSDSYS"][0] + OSD_OFFSET
        (dest / "osd_menu.bin").write_bytes(unpack(rom[base:base+OSD_SIZE]))
        print("extracted to", dest)

if __name__ == "__main__":
    main()
