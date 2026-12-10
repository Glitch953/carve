Carve
A small terminal program that looks inside a raw disk image and recovers the files it finds.
It reads the bytes of the image, not the filesystem, so it still works when the file table is damaged or the file was deleted. It only reads the image and never changes it.

Run
First make the test image: python make_demo.py
Then, from this folder: just a regular python run command (python main.py demo.img)
The test image has 11 files hidden in it and 1 broken one. Recovered files go to a folder called carved. To use your own image, put its name instead of demo.img. Options: -o to pick the output folder, --list to only list and write nothing, -t to pick types (for example -t jpg,png), --align 512 to only accept files that start on a sector, --min-size to ignore small files.

What you see
Files are printed in the order they are found in the image, one line each, as soon as they are found.
offset is where the file starts, size is how many bytes it takes, type is what it was recognised as, sha256 is the first 12 characters of its hash, and details is the image size, the number of pages, the number of entries, and so on. Recovered files are named with a number and the offset, for example 0001_00005800.jpg. The folder also gets a report.csv with the full hashes.
For photos there is one more line with what the camera wrote inside the file: the camera model, the time the photo was taken, and the GPS position in decimal degrees. If the photo has no EXIF block, no line is printed. At the end there is a count of files by type.
Types it knows: JPEG, PNG, GIF, BMP, WebP, PDF, ZIP (shown as docx, xlsx, pptx, apk or jar when it is one), 7z, SQLite, MP4/MOV/M4A, WAV, AVI, and Windows programs (exe and dll).

How it works
Every format starts with a few known bytes. The program searches the image for them, and then reads the file the way its format says. A file is only accepted if it is complete: PNG chunks have to pass their CRC, a JPEG has to reach its end marker, a ZIP has to have its central directory end exactly where the end record starts, a 7z has to match both of its CRCs, a SQLite size is page size times page count, and MP4 boxes have to follow each other up to a mdat and a moov. When a file is accepted the scan continues after its end, so a thumbnail inside a photo is not counted as a second file. When it is not accepted, the scan moves one byte on.

Limits
Only files stored in one piece are recovered. Files split into pieces on the disk are not put back together, and a file that was partly overwritten is not recovered (the broken PNG in the demo is skipped for this reason). Names and dates of the files are not recovered, because they live in the filesystem. A program with an installer attached after its last section is cut at the end of that section. It works on image files, not on a live drive, so make the image first with dd or a similar tool.

License
MIT

author
Ahmad Alhalawani
