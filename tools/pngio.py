"""Minimal PNG reading (any colour type, bit depth 1-8, palette + tRNS) and RGBA writing, pure Python."""
import struct
import zlib


def read(path):
    """(width, height, rows of [r, g, b, a] pixels)."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    pos, idat, plte, trns = 8, b"", None, None
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG"
        elif kind == b"PLTE":
            plte = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat += body
    raw = zlib.decompress(idat)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bpp = max(1, channels * depth // 8)
    stride = (w * channels * depth + 7) // 8
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        # samples
        if depth == 8:
            samples = list(line)
        else:
            samples = []
            per = 8 // depth
            mask = (1 << depth) - 1
            for byte in line:
                for k in range(per):
                    samples.append((byte >> (8 - depth * (k + 1))) & mask)
        px = []
        for x in range(w):
            s = samples[x * channels:(x + 1) * channels]
            if ctype == 3:
                r, g, b = plte[s[0]]
                a = trns[s[0]] if trns and s[0] < len(trns) else 255
            elif ctype == 0:
                v = s[0] * 255 // ((1 << depth) - 1)
                r = g = b = v
                a = 255
            elif ctype == 4:
                r = g = b = s[0]
                a = s[1]
            elif ctype == 2:
                r, g, b = s
                a = 255
            else:
                r, g, b, a = s
            px.append([r, g, b, a])
        rows.append(px)
    return w, h, rows


def write(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    out += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(out)


def tint(rows, rgb):
    """Every pixel multiplied by colour `rgb` (0xRRGGBB), as the game's item tints are."""
    r0, g0, b0 = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
    return [[[p[0] * r0 // 255, p[1] * g0 // 255, p[2] * b0 // 255, p[3]] for p in row] for row in rows]


def over(base, top):
    """`top` drawn over `base` (alpha blended); both the same size."""
    out = []
    for rb, rt in zip(base, top):
        row = []
        for b, t in zip(rb, rt):
            a = t[3] / 255
            ab = b[3] / 255
            ao = a + ab * (1 - a)
            if ao == 0:
                row.append([0, 0, 0, 0])
                continue
            row.append([round((t[k] * a + b[k] * ab * (1 - a)) / ao) for k in range(3)] + [round(ao * 255)])
        out.append(row)
    return out
