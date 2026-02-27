# Photo Date Organizer

A Python tool to organize your photos by inferring the shooting date and time from various sources (EXIF, filename, file creation time).

## Features

1.  **Detailed Date Inference**:
    *   **EXIF Metadata**: Uses `DateTimeOriginal`, `DateTimeDigitized`, or generic `DateTime`.
    *   **Filename Patterns**: Detects various formats like `YYYYMMDD_HHMMSS`, `YYYY-MM-DD HH.MM.SS`, `Timestamp`, or simple `YYYYMMDD`.
    *   **File Attributes**: Fallback to File Creation or Modification time.
2.  **Non-Destructive Renaming**:
    *   Prepends standard date format `YYYY-MM-DD_HH-MM-SS` to filenames.
    *   Replaces existing date patterns if they match the standard format style at the start of the filename.
    *   Preserves all other filename information (e.g., `IMG_001.jpg` -> `2023-01-01_12-00-00_IMG_001.jpg`).
3.  **Graphical User Interface (GUI)**:
    *   **Categorized View**: Files are grouped by the source of their inferred date (e.g., "EXIF: DateTimeOriginal" vs "Filename: YYYYMMDD").
    *   **Pagination**: Handles large numbers of files by splitting them into pages (50 per page).
    *   **Batch Selection**: Select all files on the current page or in the entire category.
    *   **Review & Apply**: visual confirmation before any changes are made.
4.  **EXIF Updates**: Adds EXIF metadata if it's missing but a date could be inferred.

## Requirements

- Python 3.6+
- Dependencies listed in `requirements.txt` (`Pillow`, `piexif`, `tqdm`, `python-dateutil`)
- `tkinter` (usually included with Python)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### GUI Mode (Recommended)

Run the graphical interface:

```bash
python3 gui.py
```

1.  **Browse**: Select the folder containing your photos.
2.  **Scan**: Click "Scan & Analyze".
3.  **Review**: Navigate through tabs (categories). Use "Next/Prev" to page through files.
4.  **Select**: Check the boxes for files you want to update. Use "Select All" buttons for convenience.
5.  **Apply**: Click "Apply Selected Changes" to execute renaming and EXIF updates.

### CLI Mode

The CLI functionality has been migrated to the GUI for better safety and control. The `photo_organizer.py` module contains the core logic if you wish to import it for scripting.

## Notes

- **HEIC Support**: The tool will rename HEIC files but **will not** update their EXIF metadata due to library limitations.
- **Backup**: Always backup your photos before running batch operations.
