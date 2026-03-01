# Photo Date Organizer

A Python tool with a web interface to organize your photos by inferring the shooting date and time from various sources (EXIF, filename, file creation time). It renames files with a standardized date prefix and optionally updates EXIF metadata.

## Features

1.  **Multi‑Source Date Inference**:
    *   **EXIF Metadata**: Uses `DateTimeOriginal`, `DateTimeDigitized`, or generic `DateTime`.
    *   **Filename Patterns**: Detects various formats like `YYYYMMDD_HHMMSS`, `YYYY-MM-DD HH.MM.SS`, `Timestamp`, or simple `YYYYMMDD`.
    *   **File Attributes**: Fallback to File Creation or Modification time.

2.  **Non‑Destructive Renaming**:
    *   Prepends standard date format `YYYY-MM-DD_HH-MM-SS` to filenames.
    *   Replaces existing date patterns if they match the standard format style at the start of the filename.
    *   Preserves all other filename information (e.g., `IMG_001.jpg` → `2023-01-01_12-00-00_IMG_001.jpg`).

3.  **Web‑Based Graphical Interface**:
    *   **Categorized View**: Files are grouped by the source of their inferred date (e.g., "EXIF: DateTimeOriginal" vs "Filename: YYYYMMDD").
    *   **Pagination**: Handles large numbers of files by splitting them into pages (50 per page).
    *   **Batch Selection**: Select all files on the current page or in the entire category.
    *   **Review & Apply**: Visual confirmation before any changes are made.
    *   **Live Preview**: Click on original filenames to view the image in a new tab.

4.  **EXIF Updates**: Adds EXIF metadata if it's missing but a date could be inferred (except for HEIC files due to library limitations).

## Requirements

- Python 3.6+
- Dependencies listed in `requirements.txt` (`Pillow`, `piexif`, `tqdm`, `python-dateutil`, `Flask`)
- A modern web browser (the interface is served locally)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Web‑GUI Mode (Recommended)

Run the Flask server:

```bash
python3 app.py
```

The server will start on `http://127.0.0.1:5000` and automatically open your default browser.

1.  **Browse**: Enter the folder containing your photos in the "Directory" field. Optionally specify directories to exclude.
2.  **Scan**: Click "Scan & Analyze". The tool will recursively scan the directory and analyze each image.
3.  **Review**: Navigate through the category tabs. Use "Previous/Next" to page through files within each category.
4.  **Select**: Check the boxes for files you want to update. Use "Select All on Page" / "Deselect Page" for convenience.
5.  **Apply**: Click "Apply Selected Changes" to execute renaming and EXIF updates. A confirmation dialog will appear before any changes are written to disk.

### CLI / Scripting

The core logic resides in `photo_organizer.py`. You can import the `PhotoOrganizer` class to perform batch operations programmatically.

Example:

```python
from photo_organizer import PhotoOrganizer

organizer = PhotoOrganizer("/path/to/photos", dry_run=True)
files = organizer.scan_directory()
organizer.analyze_files(files)
# … further processing
```

## Project Structure

```
.
├── app.py                    # Flask web‑server entry point
├── exif_datetime.py          # EXIF date‑extraction utilities
├── photo_organizer.py        # Core organizing logic
├── requirements.txt          # Python dependencies
├── templates/
│   └── index.html           # Web‑interface HTML/JavaScript
└── README.md                # This file
```

## Notes

- **HEIC Support**: The tool will rename HEIC files but **will not** update their EXIF metadata due to library limitations.
- **Backup**: Always backup your photos before running batch operations.
- **Performance**: Scanning large directories (10,000+ files) may take a minute or two. The progress is shown in the browser status.
- **Security**: The web server runs locally (`127.0.0.1:5000`) and is not exposed to the network.

## License

This project is provided under the MIT License.
