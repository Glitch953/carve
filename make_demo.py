#!/usr/bin/env python3
"""Builds demo.img: a small fake disk image with files hidden in it, for trying out carve."""
import base64
import io
import random
import sqlite3
import struct
import tempfile
import os
import zipfile
import wave
import math
import zlib

JPG = base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/4QEGRXhpZgAATU0AKgAAAAgABQEPAAIAAAAGAAAASgEQAAIAAAAOAAAAUAEyAAIAAAAUAAAAXodpAAQAAAABAAAAcoglAAQAAAABAAAAmAAAAABDYW5vbgBDYW5vbiBFT1MgODBEADIwMjY6MDM6MTQgMDk6NDE6MjIAAAGQAwACAAAAFAAAAIQAAAAAMjAyNjowMzoxNCAwOTo0MToyMgAABAABAAIAAAACTgAAAAACAAUAAAADAAAAzgADAAIAAAACRQAAAAAEAAUAAAADAAAA5gAAAAAAAAAgAAAAAQAAACEAAAABAAAAAAAAAAEAAAAjAAAAAQAAADMAAAABAAAAAAAAAAH/2wBDAA0JCgsKCA0LCgsODg0PEyAVExISEyccHhcgLikxMC4pLSwzOko+MzZGNywtQFdBRkxOUlNSMj5aYVpQYEpRUk//2wBDAQ4ODhMREyYVFSZPNS01T09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0//wAARCAAwAEADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDgkh9qmSH2qykPtU6Q+1e7zmFKsVkh9qmSH2qykPtUyQ+1TznpUqxXSH2qZIfarKQ+1TLFipdSx6NKsVlixUixZ7VYWLNTJD7VxVa/Notj1KNUxUh9qmSH2qykPtU6Q+1bc5+aUqxWSH2qZIfarKQ+1TLFipdSx6VKsVlixUixZ7VYWLPapkh9q4qtfm0Wx6dGqV0h9qmSH2qykPtUyQ+1Yc56dKsYqQ+1TpD7VYSH2qZYsCut1LH5pSrFdYsU9Ys9qsLFmpkh9q4qtfm0Wx6dGqV0h9qmSH2qykPtUyQ+1Yc56VKsV0h9qmSH2qykPtUyQ+1LnPSpVj//2Q==")  # has EXIF: camera, date, GPS
SEVENZ = base64.b64decode("N3q8ryccAASoCBuyeAAAAAAAAAAUAAAAAAAAAEt4kQfgAIEAFF0ANpls6GuUO25f0wi26ECBTEaAAAAA4ABaAFRdAACBMweuD8/Hr2gP1GpefeXX3Qg9eTikv6mJjwdiNpFiS2aVPlMCBN04BowSSdI3I3Gr7X3yHxVoJ1jfqG3M6GncmD4d4WlZlkUM77vXreM34AAAAAAXBhwBCVwABwsBAAEhIQEYDFsAAA==")
GIF = base64.b64decode("R0lGODlhIAAgAIEAAP8AAAD/AAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQAHgAAACwAAAAAIAAgAAAIWgABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFhQEyatzIMQDEjiA1fgwJciRJjiZPinyoEiXLlisdwozZcGbGlC1xqtR5kidJnyGBlnw586LRo0iTKl3KtGnFgAAh+QQBHgACACwAAAAAIAAgAIEAAP8A//8AAAAAAAAIVAADCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFiQAyasx4McDGjR0/agwpEgBJkSc/pgR5saTJliVXjoSJkqZKmywtupTJEefMjkCDCh1KtKjRowoDAgA7")


def make_png(w=64, h=64):
    rows = b"".join(b"\x00" + bytes(v for x in range(w) for v in (x * 4 % 256, y * 4 % 256, 160))
                    for y in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def make_pdf():
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 100] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            None,
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    stream = b"BT /F1 18 Tf 20 50 Td (carve demo) Tj ET"
    objs[3] = b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)


def make_docx():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", "<w:document>meeting notes</w:document>" * 20)
    return b.getvalue()


def make_sqlite():
    path = tempfile.mktemp(suffix=".db")
    db = sqlite3.connect(path)
    db.execute("create table contacts (name text, phone text)")
    db.executemany("insert into contacts values (?, ?)", [(f"person {i}", f"07{i:08d}") for i in range(200)])
    db.commit()
    db.close()
    data = open(path, "rb").read()
    os.remove(path)
    return data


def make_bmp(w=32, h=32):
    pixels = b"".join(bytes((x * 8 % 256, 80, y * 8 % 256)) for y in range(h) for x in range(w))
    header = struct.pack("<2sIHHI", b"BM", 54 + len(pixels), 0, 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(pixels), 2835, 2835, 0, 0)
    return header + dib + pixels


def box(kind, payload):
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def make_mp4():
    ftyp = box(b"ftyp", b"isom" + struct.pack(">I", 512) + b"isomiso2mp41")
    moov = box(b"moov", box(b"mvhd", bytes(100)))
    mdat = box(b"mdat", bytes((i * 7) % 251 for i in range(3000)))
    return ftyp + moov + mdat


def make_wav():
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(i / 6))) for i in range(4000)))
    return b.getvalue()


def make_exe():
    img = bytearray(0x400)
    img[0:2] = b"MZ"
    struct.pack_into("<I", img, 0x3C, 0x80)
    img[0x80:0x84] = b"PE\x00\x00"
    struct.pack_into("<HHIIIHH", img, 0x84, 0x8664, 1, 0, 0, 0, 240, 0x22)
    opt = 0x98
    struct.pack_into("<H", img, opt, 0x20B)
    struct.pack_into("<I", img, opt + 60, 0x200)
    sec = opt + 240
    img[sec:sec + 8] = b".text\x00\x00\x00"
    struct.pack_into("<IIII", img, sec + 8, 0x200, 0x1000, 0x200, 0x200)
    img[0x200:0x400] = (b"carve demo program " * 30)[:0x200]
    return bytes(img)


def build():
    rng = random.Random(7)
    noise = lambda n: rng.getrandbits(8 * n).to_bytes(n, "little")
    png = make_png()
    files = [("photo.jpg", JPG), ("video.mp4", make_mp4()), ("voice.wav", make_wav()),
             ("tool.exe", make_exe()), ("backup.7z", SEVENZ), ("notes.docx", make_docx()), ("logo.png", png),
             ("report.pdf", make_pdf()), ("contacts.db", make_sqlite()),
             ("anim.gif", GIF), ("icon.bmp", make_bmp()),
             ("broken.png (cut off, will be skipped)", png[:len(png) * 6 // 10])]
    img = bytearray(noise(512 * 40))
    manifest = []
    for name, data in files:
        img += b"\x00" * 512 * rng.randint(2, 20)
        manifest.append((name, len(img), len(data)))
        img += data
        img += b"\x00" * (-len(img) % 512)
        img += noise(512 * rng.randint(1, 6))
    img += b"\x00" * 512 * 30
    open("demo.img", "wb").write(img)
    print(f"demo.img written ({len(img)} bytes). Hidden inside:")
    for name, off, size in manifest:
        print(f"  0x{off:08x}  {size:>7} bytes  {name}")
    return files


if __name__ == "__main__":
    build()
