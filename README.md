# Carve

A small terminal program that gets files back out of a raw disk image. It reads the raw bytes and ignores the filesystem, so it works even if the file table is broken or the files were deleted. It only reads the image, it never changes it.

## How it works

Every file format starts with a few known bytes. Carve searches the image for them, then reads the file the way its format says. A file only counts if it's complete:

- **PNG:** every chunk passes its CRC
- **JPEG:** reaches the end marker
- **ZIP:** the central directory ends exactly where the end record starts
- **7z:** both CRCs match
- **SQLite:** size = page size × page count
- **MP4:** boxes follow each other up to a mdat and a moov

If a file is accepted, the scan continues after its end (so a thumbnail inside a photo isn't counted as a second file). If not, it moves one byte forward.

## Supported types

- **Images:** JPEG, PNG, GIF, BMP, WebP
- **Documents:** PDF
- **Archives:** ZIP (shown as docx, xlsx, pptx, apk or jar when it is one), 7z
- **Databases:** SQLite
- **Audio/video:** MP4/MOV/M4A, WAV, AVI
- **Programs:** Windows exe and dll

## Limits

- Only files stored in one piece are recovered. Fragmented files are not put back together.
- Partly overwritten files are skipped (that's why the broken PNG in the demo is skipped).
- Names and dates are not recovered, because they live in the filesystem.
- A program with an installer attached after its last section is cut at the end of that section.
- It works on image files, not live drives. Make an image first with `dd`.

## Usage

You only need Python 3. Clone the repo and you're ready.

Make the test image (11 hidden files + 1 broken one):

```
python make_demo.py
```

Run Carve:

```
python main.py demo.img
```

Recovered files go into the `carved` folder, named like `0001_00005800.jpg`, together with a `report.csv` that has the full hashes.

![Carve output](screenshots/demo.png)

Each line shows: **offset** (where the file starts), **size**, **type**, **sha256** (first 12 characters) and **details** (image size, pages, entries...). Photos get an extra line with the camera model, the time taken and the GPS position, if they have EXIF. At the end you get a count of files by type.

## Options

| Option | What it does |
|---|---|
| `-o` | output folder |
| `--list` | only list files, write nothing |
| `-t` | choose types, e.g. `-t jpg,png` |
| `--align 512` | only accept files that start on a sector |
| `--min-size` | ignore small files |

Example:

```
python main.py disk.img -o recovered -t jpg,png --align 512
```

## Help

- **No files found:** try again without `--align` and `--min-size`. The files might be split up or overwritten.
- **Too many tiny results:** use `--min-size`.
- **Want to check first:** use `--list`.

Run `python main.py --help` to see everything.

## License

MIT, see LICENSE.md.

Author: Ahmad Alhalawani
