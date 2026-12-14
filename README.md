# Carve

A Python-based tool it use for craving the raw disk.

## Description

Crave is a tool its based in python its a tool help, the digital forensics to recover and the deleted or the hidden files.
its search and find them from the raw disk images its use to find the signatures of te file.
The type of the files ca recover it:

- **PNG:**
- **JPEG:**
- **ZIP:**
- **7z:**
- **SQLite:**
- **MP4:**
 
### Things The Tool Cant Make it 

- The a part files cant rebulid it.
- If the prosees faild if he search for the file he will skipped.
- Cant to recovered the original filename and the excatel time.
- The Programs with a installers cant recovered only if there some sections are still working.
- Carve works with disk image files, not with a live disk like a hard disk or ssd.

### OS Can Run It

- Python 3.x
- Windows, Linux, or Kali Linux
- A raw disk image file

### Downloading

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

### CLI Options

| Option | Description |
|---|---|
| `-o` | The output type |
| `--list` | List let you to see the files without recovering them |
| `-t` | You Can use it to Select file type to recover it |
| `--align` | Here you Need files to start at a specific thing  |
| `--min-size` | It Ignore files smaller than the specified size |

```bash
python main.py disk.img --list
```

```bash
python main.py --help
```


## Help

**No files found:**

- Try to run it without the `--align`.
- Remove the `--min-size`.
- The files can be overwritten.

## License

This project is licensed under the MIT License. See [LICENSE.md](LICENSE.md) for details.

## Author

**Ahmad Alhalawani**
