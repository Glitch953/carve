# Carve – Raw Disk File Recovery Tool

A Python-based tool for file carving file recover files from raw disk images.

## Description

Carve is a digital forensics tool designed to recover or deleted or hidden files from raw disk images.
Carve search for known file signatures or validates each candidate.
The type of Files can recover is :

- **PNG:**
- **JPEG:**
- **ZIP:**
- **7z:**
- **SQLite:**
- **MP4:**

When a valid file is found scanning continues after its end torecovering it 

### Limitations

- Only the files are with the same folder are recovered.
- The a part files (Fragmented) cant rebulid it.
- The validation fails are skipped.
- Cant to recovered the original filename and the original time.
- The Programs with a installers cant recovered only if there a executable sections
- Carve works with disk image files, not with a live disk.

## Getting Started

### Dependencies

- Python 3.x
- Windows, Linux, or Kali Linux
- A raw disk image file

### Installing

Clone the repository:

```bash
git clone https://github.com/Glitch953/Carve.git
```

```bash
cd Carve
```

```bash
python make_demo.py
```

```bash
python main.py demo.img
```

### Command-Line Options

| Option | Description |
|---|---|
| `-o` | The output type |
| `--list` | List found files without recovering them |
| `-t` | Select file type to recover it |
| `--align` | Need files to start at a specific  |
| `--min-size` | It Ignore files smaller than the specified size |

```bash
python main.py disk.img --list
```

```bash
python main.py --help
```

### Output

- **Offset:** Starting position in the disk image.
- **Size:** Know the file size.
- **Type:** Detected file type.
- **SHA-256:** First 12 characters of the file hash.
- **Details:** A specific information.

## Help

**No files found:**

- Try running without `--align`.
- Remove the `--min-size` restriction.
- The files may be overwritten.

## License

This project is licensed under the MIT License. See [LICENSE.md](LICENSE.md) for details.

## Author

**Ahmad Alhalawani**
