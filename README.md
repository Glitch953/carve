# Carve

A small terminal program that recovers files from a raw disk image by reading its bytes, not its filesystem.

## Description

Carve looks inside a raw disk image and recovers the files it finds. Because it reads the bytes of the image and not the filesystem, it still works when the file table is damaged or the file was deleted. It only reads the image and never changes it.

Every format starts with a few known bytes. Carve searches the image for them, then reads the file the way its format says. A file is only accepted if it is complete:

- **PNG:** chunks have to pass their CRC
- **JPEG:** has to reach its end marker
- **ZIP:** the central directory has to end exactly where the end record starts
- **7z:** has to match both of its CRCs
- **SQLite:** size is page size times page count
- **MP4:** boxes have to follow each other up to a `mdat` and a `moov`

When a file is accepted, the scan continues after its end, so a thumbnail inside a photo is not counted as a second file. When it is not accepted, the scan moves one byte on.

**Types it knows:**

- **Images:** JPEG, PNG, GIF, BMP, WebP
- **Documents:** PDF
- **Archives:** ZIP (shown as docx, xlsx, pptx, apk or jar when it is one), 7z
- **Databases:** SQLite
- **Audio and video:** MP4/MOV/M4A, WAV, AVI
- **Programs:** Windows exe and dll

**Limits:**

- Only files stored in one piece are recovered. Files split into pieces on the disk are not put back together.
- A file that was partly overwritten is not recovered (the broken PNG in the demo is skipped for this reason).
- Names and dates of the files are not recovered, because they live in the filesystem.
- A program with an installer attached after its last section is cut at the end of that section.
- It works on image files, not on a live drive, so make the image first with `dd` or a similar tool.

## Screenshots

![Carve output](screenshots/demo.png)

*Running `python main.py demo.img`.*

What you see in the output:

| Column | Meaning |
|---|---|
| `offset` | Where the file starts |
| `size` | How many bytes it takes |
| `type` | What it was recognised as |
| `sha256` | First 12 characters of its hash |
| `details` | Image size, number of pages, number of entries, and so on |

Files are printed in the order they are found, one line each, as soon as they are found. For photos there is one more line with the camera model, the time the photo was taken, and the GPS position in decimal degrees (no line if the photo has no EXIF block). At the end there is a count of files by type.

## Getting Started

### Dependencies

- Python 3
- Any OS that runs Python (Windows, Linux, macOS)
- A raw disk image to scan (make one with `dd` or a similar tool)

### Installing

1. Download or clone this repository.
2. Open a terminal in the project folder.
3. No other changes to files or folders are needed.

### Executing program

1. Make the test image (it has 11 files hidden in it and 1 broken one):

   ```bash
   python make_demo.py
   ```

2. Run Carve on the image:

   ```bash
   python main.py demo.img
   ```

3. Recovered files go to a folder called `carved`. They are named with a number and the offset, for example `0001_00005800.jpg`. The folder also gets a `report.csv` with the full hashes.

To use your own image, put its name instead of `demo.img`.

**Options**

| Option | What it does |
|---|---|
| `-o` | Pick the output folder |
| `--list` | Only list files, write nothing |
| `-t` | Pick types, for example `-t jpg,png` |
| `--align 512` | Only accept files that start on a sector |
| `--min-size` | Ignore small files |

Example:

```bash
python main.py disk.img -o recovered -t jpg,png --align 512
```

## Help

- **No files found:** the files may be split into pieces or partly overwritten. Try without `--align` and `--min-size`.
- **Too many small results:** use `--min-size` to ignore small files.
- **Want to check before writing anything:** use `--list`.
- **Image not found:** check the path to the image file.

To see all options:

```bash
python main.py --help
```

## License

This project is licensed under the MIT License - see the LICENSE.md file for details.

**Author:** Ahmad Alhalawani
