#!/usr/bin/env python3
"""carve - recover files from a raw disk image by their content, not by the filesystem."""
import argparse
import csv
import hashlib
import mmap
import os
import struct
import sys
import zlib

__version__ = "1.0.0"


# ---------------------------------------------------------------- helpers

def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n} B" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def skip_subblocks(m, i):
    """GIF data sub-blocks: length byte + data, ended by a zero length."""
    while True:
        n = m[i]
        i += 1 + n
        if n == 0:
            return i


# ---------------------------------------------------------------- parsers
# Each parser gets the mmap and the offset where the signature was found.
# It returns (end_offset, details, extension) or None if the bytes there
# are not really a complete file of that type.

def parse_png(m, pos):
    n = len(m)
    i = pos + 8
    first, w, h = True, 0, 0
    while i + 12 <= n:
        length, = struct.unpack_from(">I", m, i)
        ctype = m[i + 4:i + 8]
        if i + 12 + length > n:
            return None
        data = m[i + 8:i + 8 + length]
        crc, = struct.unpack_from(">I", m, i + 8 + length)
        if zlib.crc32(ctype + data) != crc:
            return None
        if first:
            if ctype != b"IHDR" or length != 13:
                return None
            w, h = struct.unpack(">II", data[:8])
            first = False
        i += 12 + length
        if ctype == b"IEND":
            return i, f"{w}x{h}", "png"
    return None


SOF_MARKERS = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


def parse_jpeg(m, pos):
    n = len(m)
    i = pos + 2
    dims, scans = None, 0
    while i < n:
        if m[i] != 0xFF:
            return None
        while i < n and m[i] == 0xFF:       # fill bytes
            i += 1
        if i >= n:
            return None
        code = m[i]
        i += 1
        if code == 0xD9:                     # end of image
            return (i, dims, "jpg") if dims and scans else None
        if code == 0x01 or 0xD0 <= code <= 0xD8:   # markers without a length
            continue
        length, = struct.unpack_from(">H", m, i)
        if length < 2:
            return None
        if code in SOF_MARKERS:
            h, w = struct.unpack_from(">HH", m, i + 3)
            dims = f"{w}x{h}"
        i += length
        if code == 0xDA:                     # start of scan: skip compressed data
            scans += 1
            while True:
                j = m.find(b"\xff", i)
                if j == -1 or j + 1 >= n:
                    return None
                nxt = m[j + 1]
                if nxt == 0 or 0xD0 <= nxt <= 0xD7:   # stuffed byte / restart marker
                    i = j + 2
                elif nxt == 0xFF:
                    i = j + 1
                else:
                    i = j
                    break
    return None


def parse_gif(m, pos):
    if m[pos:pos + 6] not in (b"GIF87a", b"GIF89a"):
        return None
    w, h, flags = struct.unpack_from("<HHB", m, pos + 6)
    i = pos + 13
    if flags & 0x80:
        i += 3 * 2 ** ((flags & 7) + 1)
    frames = 0
    while True:
        b = m[i]
        if b == 0x3B:
            return (i + 1, f"{w}x{h}, {frames} frame(s)", "gif") if frames else None
        if b == 0x21:
            i = skip_subblocks(m, i + 2)
        elif b == 0x2C:
            frames += 1
            f2 = m[i + 9]
            i += 10
            if f2 & 0x80:
                i += 3 * 2 ** ((f2 & 7) + 1)
            i = skip_subblocks(m, i + 1)
        else:
            return None


def parse_pdf(m, pos):
    nxt = m.find(b"%PDF-", pos + 5)
    limit = nxt if nxt != -1 else len(m)
    eof = m.rfind(b"%%EOF", pos, limit)
    if eof == -1 or m.rfind(b"startxref", pos, eof) == -1:
        return None
    end = eof + 5
    while end < limit and m[end] in (0x0D, 0x0A) and end < eof + 7:
        end += 1
    return end, "version " + m[pos + 5:pos + 8].decode("ascii", "replace"), "pdf"


def parse_zip(m, pos):
    n = len(m)
    e = m.find(b"PK\x05\x06", pos)
    while e != -1 and e + 22 <= n:
        total, = struct.unpack_from("<H", m, e + 10)
        cd_size, cd_off, clen = struct.unpack_from("<IIH", m, e + 12)
        # the central directory has to end exactly where this record starts
        if (pos + cd_off + cd_size == e and e + 22 + clen <= n
                and m[pos + cd_off:pos + cd_off + 4] == b"PK\x01\x02"):
            names, p = [], pos + cd_off
            for _ in range(total):
                if m[p:p + 4] != b"PK\x01\x02":
                    break
                nl, xl, cl = struct.unpack_from("<HHH", m, p + 28)
                names.append(m[p + 46:p + 46 + nl].decode("utf-8", "replace"))
                p += 46 + nl + xl + cl
            kind = "zip"
            if "[Content_Types].xml" in names:
                kind = "docx" if any(x.startswith("word/") for x in names) else \
                       "xlsx" if any(x.startswith("xl/") for x in names) else \
                       "pptx" if any(x.startswith("ppt/") for x in names) else "zip"
            elif "AndroidManifest.xml" in names:
                kind = "apk"
            elif "META-INF/MANIFEST.MF" in names:
                kind = "jar"
            return e + 22 + clen, f"{total} entries", kind
        e = m.find(b"PK\x05\x06", e + 1)
    return None


def parse_sqlite(m, pos):
    page, = struct.unpack_from(">H", m, pos + 16)
    page = 65536 if page == 1 else page
    if page < 512 or page & (page - 1):
        return None
    change, = struct.unpack_from(">I", m, pos + 24)
    count, = struct.unpack_from(">I", m, pos + 28)
    valid_for, = struct.unpack_from(">I", m, pos + 92)
    if count == 0 or change != valid_for:     # page count in the header is not trustworthy
        return None
    end = pos + page * count
    if end > len(m):
        return None
    return end, f"{count} pages of {page} bytes", "sqlite"


def parse_bmp(m, pos):
    size, = struct.unpack_from("<I", m, pos + 2)
    reserved = struct.unpack_from("<HH", m, pos + 6)
    offset, dib = struct.unpack_from("<II", m, pos + 10)
    if (reserved != (0, 0) or dib not in (12, 40, 52, 56, 64, 108, 124)
            or offset < 14 + dib or offset > size or pos + size > len(m)):
        return None
    if dib == 12:
        w, h = struct.unpack_from("<HH", m, pos + 18)
    else:
        planes, = struct.unpack_from("<H", m, pos + 26)
        if planes != 1:
            return None
        w, h = struct.unpack_from("<ii", m, pos + 18)
    h = abs(h)
    if not (0 < w < 65536 and 0 < h < 65536):
        return None
    return pos + size, f"{w}x{h}", "bmp"


def parse_riff(m, pos):
    size, = struct.unpack_from("<I", m, pos + 4)
    form = m[pos + 8:pos + 12]
    end = pos + 8 + size + (size & 1)
    if form not in (b"WAVE", b"AVI ", b"WEBP") or size < 12 or end > len(m):
        return None
    if form == b"WAVE":
        if m[pos + 12:pos + 16] != b"fmt ":
            return None
        ch, rate = struct.unpack_from("<HI", m, pos + 22)
        bits, = struct.unpack_from("<H", m, pos + 34)
        return end, f"{ch} ch, {rate} Hz, {bits} bit", "wav"
    return end, form.decode().strip().lower(), "avi" if form == b"AVI " else "webp"


MP4_BOXES = {b"ftyp", b"moov", b"mdat", b"free", b"skip", b"wide", b"moof",
             b"mfra", b"styp", b"sidx", b"meta", b"uuid", b"pdin"}


def parse_mp4(m, start):
    n = len(m)
    brand = m[start + 8:start + 12]
    i, seen = start, []
    while i + 8 <= n:
        size, = struct.unpack_from(">I", m, i)
        kind = m[i + 4:i + 8]
        if size == 1:
            size, = struct.unpack_from(">Q", m, i + 8)
        if size < 8 or kind not in MP4_BOXES or i + size > n:
            break
        if not seen and kind != b"ftyp":
            break
        seen.append(kind)
        i += size
    if b"mdat" not in seen or not ({b"moov", b"moof"} & set(seen)):
        return None
    ext = "m4a" if brand.startswith(b"M4A") else "mov" if brand.startswith(b"qt") else "mp4"
    return i, f"brand {brand.decode('latin-1').strip()}, {len(seen)} boxes", ext


def parse_pe(m, pos):
    lfanew, = struct.unpack_from("<I", m, pos + 0x3C)
    if not 0x40 <= lfanew <= 0x1000 or m[pos + lfanew:pos + lfanew + 4] != b"PE\x00\x00":
        return None
    p = pos + lfanew + 4
    machine, nsec = struct.unpack_from("<HH", m, p)
    opt_size, chars = struct.unpack_from("<HH", m, p + 16)
    arch = {0x14C: "x86", 0x8664: "x64", 0xAA64: "arm64", 0x1C4: "arm"}.get(machine)
    if arch is None or not 0 < nsec <= 96:
        return None
    opt = p + 20
    magic, = struct.unpack_from("<H", m, opt)
    if magic not in (0x10B, 0x20B):
        return None
    end, = struct.unpack_from("<I", m, opt + 60)         # size of headers
    table = opt + opt_size
    for k in range(nsec):
        raw_size, raw_ptr = struct.unpack_from("<II", m, table + 40 * k + 16)
        end = max(end, raw_ptr + raw_size)
    dd = opt + (96 if magic == 0x10B else 112) + 4 * 8   # certificate table entry
    cert_off, cert_size = struct.unpack_from("<II", m, dd)
    if cert_off:
        end = max(end, cert_off + cert_size)
    if pos + end > len(m):
        return None
    return pos + end, f"{arch}, {nsec} sections", "dll" if chars & 0x2000 else "exe"


def parse_7z(m, pos):
    start_crc, off, size, next_crc = struct.unpack_from("<IQQI", m, pos + 8)
    if zlib.crc32(m[pos + 12:pos + 32]) != start_crc:
        return None
    end = pos + 32 + off + size
    if end > len(m) or zlib.crc32(m[pos + 32 + off:end]) != next_crc:
        return None
    return end, f"version {m[pos + 6]}.{m[pos + 7]}", "7z"


# ---------------------------------------------------------------- metadata (EXIF)

TIFF_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1}


def read_ifd(t, e, off):
    out = {}
    count, = struct.unpack_from(e + "H", t, off)
    for k in range(count):
        tag, typ, cnt = struct.unpack_from(e + "HHI", t, off + 2 + 12 * k)
        size = TIFF_SIZES.get(typ, 0) * cnt
        at = off + 2 + 12 * k + 8
        if size > 4:
            at, = struct.unpack_from(e + "I", t, at)
        raw = t[at:at + size]
        if typ == 2:
            out[tag] = raw.split(b"\x00")[0].decode("latin-1").strip()
        elif typ == 3:
            out[tag] = struct.unpack(e + f"{cnt}H", raw)
        elif typ == 4:
            out[tag] = struct.unpack(e + f"{cnt}I", raw)
        elif typ == 5:
            v = struct.unpack(e + f"{2 * cnt}I", raw)
            out[tag] = tuple(v[j] / v[j + 1] if v[j + 1] else 0.0 for j in range(0, len(v), 2))
    return out


def gps_degrees(dms, ref):
    deg = dms[0] + dms[1] / 60 + dms[2] / 3600
    return -deg if ref in ("S", "W") else deg


def exif_info(data):
    """Camera, date and GPS position from a JPEG's EXIF block, or '' if there is none."""
    i = 2
    try:
        while i + 4 <= len(data) and data[i] == 0xFF and data[i + 1] not in (0xDA, 0xD9):
            length, = struct.unpack_from(">H", data, i + 2)
            if data[i + 1] == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
                t = data[i + 10:i + 2 + length]
                e = "<" if t[:2] == b"II" else ">"
                ifd0 = read_ifd(t, e, struct.unpack_from(e + "I", t, 4)[0])
                make, model = ifd0.get(0x010F, ""), ifd0.get(0x0110, "")
                parts = [model if model.startswith(make) else f"{make} {model}".strip()]
                date = ifd0.get(0x0132)
                if 0x8769 in ifd0:
                    sub = read_ifd(t, e, ifd0[0x8769][0])
                    date = sub.get(0x9003, date)
                if date:
                    parts.append(date.replace(":", "-", 2))
                if 0x8825 in ifd0:
                    g = read_ifd(t, e, ifd0[0x8825][0])
                    if all(k in g for k in (1, 2, 3, 4)):
                        parts.append(f"GPS {gps_degrees(g[2], g[1]):.5f}, {gps_degrees(g[4], g[3]):.5f}")
                return ", ".join(p for p in parts if p)
            i += 2 + length
    except (struct.error, IndexError, ValueError):
        pass
    return ""


FORMATS = {
    # name: (signature, parser, offset of the signature inside the file)
    "jpg": (b"\xff\xd8\xff", parse_jpeg, 0),
    "png": (b"\x89PNG\r\n\x1a\n", parse_png, 0),
    "gif": (b"GIF8", parse_gif, 0),
    "pdf": (b"%PDF-", parse_pdf, 0),
    "zip": (b"PK\x03\x04", parse_zip, 0),
    "7z": (b"7z\xbc\xaf\x27\x1c", parse_7z, 0),
    "sqlite": (b"SQLite format 3\x00", parse_sqlite, 0),
    "bmp": (b"BM", parse_bmp, 0),
    "riff": (b"RIFF", parse_riff, 0),
    "mp4": (b"ftyp", parse_mp4, 4),
    "exe": (b"MZ", parse_pe, 0),
}


# ---------------------------------------------------------------- scanner

def carve(m, kinds, align, min_size=0):
    """Yield (kind, start, end, details, ext) for every complete file found."""
    nxt = {k: m.find(FORMATS[k][0]) for k in kinds}
    cursor = 0
    while True:
        live = {k: p for k, p in nxt.items() if p != -1}
        if not live:
            return
        kind = min(live, key=live.get)
        hit = live[kind]
        sig, parser, sig_off = FORMATS[kind]
        start = hit - sig_off
        result = None
        if start >= cursor and start % align == 0:
            try:
                result = parser(m, start)
            except (IndexError, struct.error, ValueError):
                result = None
        if result and result[0] - start >= min_size:
            end, details, ext = result
            yield kind, start, end, details, ext
            cursor = end
            for k in nxt:                       # skip everything inside the file just found
                if nxt[k] != -1 and nxt[k] - FORMATS[k][2] < end:
                    nxt[k] = m.find(FORMATS[k][0], end + FORMATS[k][2])
        else:
            nxt[kind] = m.find(sig, hit + 1)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="carve",
                                 description="Recover files from a raw disk image.")
    ap.add_argument("image", help="raw disk image (dd, .img, .raw, .bin)")
    ap.add_argument("-o", "--out", default="carved", help="output folder (default: carved)")
    ap.add_argument("-l", "--list", action="store_true", help="only list what is found, write nothing")
    ap.add_argument("-t", "--types", default=",".join(FORMATS),
                    help="comma separated: " + ",".join(FORMATS))
    ap.add_argument("-a", "--align", type=int, default=1, metavar="BYTES",
                    help="only accept files starting at a multiple of this, e.g. 512")
    ap.add_argument("-m", "--min-size", type=int, default=0, metavar="BYTES",
                    help="ignore files smaller than this")
    ap.add_argument("-v", "--version", action="version", version=__version__)
    args = ap.parse_args(argv)

    kinds = [k.strip() for k in args.types.split(",") if k.strip()]
    bad = [k for k in kinds if k not in FORMATS]
    if bad or args.align < 1:
        ap.error(f"unknown type {bad}" if bad else "--align must be 1 or more")
    if not os.path.isfile(args.image):
        ap.error(f"file not found: {args.image}")
    size = os.path.getsize(args.image)
    if size == 0:
        ap.error("image is empty")

    if not args.list:
        os.makedirs(args.out, exist_ok=True)

    print(f"\n{args.image}  ({human(size)})\n")
    print(f"{'#':>3}  {'offset':<12} {'size':<10} {'type':<7} {'sha256':<14} details")
    print("-" * 72)

    rows, total = [], 0
    with open(args.image, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        for kind, start, end, details, ext in carve(m, kinds, args.align, args.min_size):
            data = m[start:end]
            digest = hashlib.sha256(data).hexdigest()
            n = len(rows) + 1
            name = f"{n:04d}_{start:08x}.{ext}"
            if not args.list:
                with open(os.path.join(args.out, name), "wb") as out:
                    out.write(data)
            meta = exif_info(data) if ext == "jpg" else ""
            rows.append([n, start, end - start, ext, digest, details, meta, name])
            total += end - start
            print(f"{n:>3}  0x{start:08x}   {human(end - start):<10} {ext:<7} {digest[:12]:<14} {details}",
                  flush=True)
            if meta:
                print(f"{'':>3}  {'':<12} {'':<10} {'':<7} {'':<14} meta: {meta}", flush=True)

    if not rows:
        print("nothing found")
        return 0
    print("-" * 72)
    by_type = {}
    for r in rows:
        by_type[r[3]] = by_type.get(r[3], 0) + 1
    print("by type: " + ", ".join(f"{k} {v}" for k, v in sorted(by_type.items())))
    if args.list:
        print(f"{len(rows)} files found, {human(total)} (nothing written)\n")
    else:
        with open(os.path.join(args.out, "report.csv"), "w", newline="") as rep:
            w = csv.writer(rep)
            w.writerow(["number", "offset", "size", "type", "sha256", "details", "metadata", "file"])
            w.writerows(rows)
        print(f"{len(rows)} files carved, {human(total)} -> {args.out}{os.sep}  (report.csv has the full hashes)\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
