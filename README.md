# Carve – Raw Disk File Recovery Tool

A Python-based file carving tool that recover files from raw disk images without relying on filesystem metadata.

## Description

Carve is a command-line digital forensics tool designed to recover deleted or hidden files from raw disk images.
Carve search for known file signatures and validates each candidate using its format-specific structure and integrity checks.
A file is only recovered when it passes its validation requirements:

- **PNG:**
- **JPEG:**
- **ZIP:**
- **7z:**
- **SQLite:**
- **MP4:**

When a valid file is found, scanning continues after its end to avoid recovering embedded content as a separate file.

### Limitations

- Only contiguous files are recovered.
- Fragmented files cannot be reconstructed.
- Partially overwritten files are skipped when validation fails.
- Original filenames and filesystem timestamps cannot be recovered.
- Programs with appended installers may be recovered only up to the end of their executable sections.
- Carve works with disk image files, not directly with live drives.

## Getting Started

### Dependencies

- Python 3.x
- Windows, Linux, or Kali Linux
- A raw disk image file (IMG or another supported raw image format)

### Installing

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/Carve.git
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
| `-o` | The output directory |
| `--list` | List detected files without recovering them |
| `-t` | Select file types to recover |
| `--align` | Require files to start at a specific alignment |
| `--min-size` | Ignore files smaller than the specified size |

```bash
python main.py disk.img --list
```

```bash
python main.py --help
```

### Output

- **Offset:** Starting position in the disk image.
- **Size:** Recovered file size.
- **Type:** Detected file format.
- **SHA-256:** First 12 characters of the file hash.
- **Details:** Format-specific information.

## Help

**No files found:**

- Try running without `--align`.
- Remove the `--min-size` restriction.
- The files may be fragmented or overwritten.

## License

This project is licensed under the MIT License. See [LICENSE.md](LICENSE.md) for details.

## Author

**Ahmad Alhalawani**
