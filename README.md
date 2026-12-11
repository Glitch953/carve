Carve

A small terminal program that looks inside a raw disk image and recovers the files it finds.

It reads the bytes of the image, not the filesystem, so it still works when the file table is damaged or the file was deleted. It only reads the image and never changes it.

Run
Make the test image:
bash
python make_demo.py
From this folder, run:
bash
python main.py demo.img

The test image has 11 files hidden in it and 1 broken one. Recovered files go to a folder called carved.

To use your own image, put its name instead of demo.img.

Options
Option	What it does
-o	Pick the output folder
--list	Only list files, write nothing
-t	Pick types, for example -t jpg,png
--align 512	Only accept files that start on a sector
--min-size	Ignore small files
What you see

Files are printed in the order they are found in the image, one line each, as soon as they are found.

Column	Meaning
offset	Where the file starts
size	How many bytes it takes
type	What it was recognised as
sha256	First 12 characters of its hash
details	Image size, number of pages, number of entries, and so on

Recovered files are named with a number and the offset, for example 0001_00005800.jpg. The output folder also gets a report.csv with the full hashes.

For photos there is one more line with what the camera wrote inside the file: the camera model, the time the photo was taken, and the GPS position in decimal degrees. If the photo has no EXIF block, no line is printed.

At the end there is a count of files by type.

Types it knows
Images: JPEG, PNG, GIF, BMP, WebP
Documents: PDF
Archives: ZIP (shown as docx, xlsx, pptx, apk or jar when it is one), 7z
Databases: SQLite
Audio and video: MP4/MOV/M4A, WAV, AVI
Programs: Windows exe and dll
How it works

Every format starts with a few known bytes. The program searches the image for them, and then reads the file the way its format says.

A file is only accepted if it is complete:

PNG: chunks have to pass their CRC
JPEG: has to reach its end marker
ZIP: the central directory has to end exactly where the end record starts
7z: has to match both of its CRCs
SQLite: size is page size times page count
MP4: boxes have to follow each other up to a mdat and a moov

When a file is accepted, the scan continues after its end, so a thumbnail inside a photo is not counted as a second file. When it is not accepted, the scan moves one byte on.

Limits
Only files stored in one piece are recovered. Files split into pieces on the disk are not put back together.
A file that was partly overwritten is not recovered (the broken PNG in the demo is skipped for this reason).
Names and dates of the files are not recovered, because they live in the filesystem.
A program with an installer attached after its last section is cut at the end of that section.
It works on image files, not on a live drive, so make the image first with dd or a similar tool.
License

MIT

Author: Ahmad Alhalawani
