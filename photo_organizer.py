import os
import re
import time
import argparse
from datetime import datetime
from pathlib import Path
import piexif
from PIL import Image
from tqdm import tqdm
import mimetypes

# Initialize mimetypes
mimetypes.init()

class PhotoOrganizer:
    # Directories we automatically ignore when scanning.
    # The user can still override via the `exclude_dirs` argument, but if
    # nothing is provided we fall back to a sensible default.
    _DEFAULT_EXCLUDE = {"Photos Library.photoslibrary", "pap.er"}

    def __init__(self, target_dir, dry_run=True, exclude_dirs=None):
        self.target_dir = Path(target_dir).resolve()
        self.dry_run = dry_run
        # `exclude_dirs` behaves like this:
        #   * None   -> use the default list (`_DEFAULT_EXCLUDE`)
        #   * ""    -> user explicitly cleared filter, so use empty set
        #   * other  -> comma‑separated list of names
        if exclude_dirs is None:
            self.exclude_dirs = set(self._DEFAULT_EXCLUDE)
        else:
            # strip whitespace; if result is empty string, treat as empty set
            txt = exclude_dirs.strip()
            self.exclude_dirs = set(txt.split(',')) if txt else set()
        self.supported_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.webp'}
        
        # Results stored as list of dicts:
        # {
        #   "path": "/...", 
        #   "original_name": "...", 
        #   "new_name": "...", 
        #   "date": datetime(...), 
        #   "source": "EXIF: DateTimeOriginal", 
        #   "status": "pending" 
        # }
        self.analyzed_files = []
        self.skipped = []

    def scan_directory(self):
        # Generator or just list? For GUI, generator is better for progress bars.
        # But for now, let's keep it simple.
        files = []
        
        for root, dirs, filenames in os.walk(self.target_dir):
            # Filter out excluded directories in-place to skip traversing them
            dirs[:] = [d for d in dirs if d.strip() not in self.exclude_dirs]
            
            for filename in filenames:
                ext = os.path.splitext(filename)[1].lower()
                if ext in self.supported_extensions:
                    files.append(os.path.join(root, filename))
        return files

    def get_date_from_exif(self, file_path, high_priority_only=False):
        try:
            exif_dict = piexif.load(file_path)
            
            # DateTimeOriginal
            if piexif.ExifIFD.DateTimeOriginal in exif_dict['Exif']:
                date_str = exif_dict['Exif'][piexif.ExifIFD.DateTimeOriginal].decode('utf-8')
                return datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S"), "EXIF: DateTimeOriginal"
            
            # DateTimeDigitized
            if piexif.ExifIFD.DateTimeDigitized in exif_dict['Exif']:
                date_str = exif_dict['Exif'][piexif.ExifIFD.DateTimeDigitized].decode('utf-8')
                return datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S"), "EXIF: DateTimeDigitized"
                
            if high_priority_only:
                return None, None
                
            # DateTime in 0th IFD (Generic DateTime, often less reliable or modified date)
            if piexif.ImageIFD.DateTime in exif_dict['0th']:
                date_str = exif_dict['0th'][piexif.ImageIFD.DateTime].decode('utf-8')
                return datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S"), "EXIF: Image DateTime"
                
        except Exception:
            pass
        return None, None

    def get_date_from_filename(self, filename):
        # Patterns with descriptions
        patterns = [
            (r'(\d{4})[-_]?(\d{2})[-_]?(\d{2})[-_ ]?(\d{2})[-_.:]?(\d{2})[-_.:]?(\d{2})', "%Y%m%d%H%M%S", "Filename: YYYYMMDD_HHMMSS"),
            (r'(\d{4})-(\d{2})-(\d{2})\s+(\d{2})\.(\d{2})\.(\d{2})', "%Y-%m-%d %H.%M.%S", "Filename: YYYY-MM-DD HH.MM.SS"),
            (r'(?:^|[-_])(\d{8})(?:$|[-_.])', "%Y%m%d", "Filename: YYYYMMDD"), # Only date
        ]
        
        for pattern, fmt, desc in patterns:
            match = re.search(pattern, filename)
            if match:
                try:
                    # Construct valid datetime
                    if fmt == "%Y%m%d":
                         # Only date found, assume 00:00:00?
                         d_str = match.group(1)
                         dt = datetime.strptime(d_str, "%Y%m%d")
                         return dt, desc
                    
                    parts = [int(g) for g in match.groups()]
                    dt = datetime(*parts)
                    return dt, desc
                except ValueError:
                    continue
        
        # Timestamp
        ts_pattern = r'(1\d{9}|1\d{12})'
        match = re.search(ts_pattern, filename)
        if match:
            ts = int(match.group(1))
            if len(str(ts)) == 13:
                ts /= 1000
            if 946684800 <= ts <= 1999999999: 
                 return datetime.fromtimestamp(ts), "Filename: Timestamp"

        return None, None

    def get_date_from_stat(self, file_path):
        stat = os.stat(file_path)
        try:
            birthtime = stat.st_birthtime
            return datetime.fromtimestamp(birthtime), "File System: Creation Time"
        except AttributeError:
            return datetime.fromtimestamp(stat.st_mtime), "File System: Modification Time"

    def analyze_files(self, files, progress_callback=None):
        self.analyzed_files = []
        self.skipped = []
        
        # Track used filenames to prevent collisions
        # Key: (dir_path, filename_lower) -> count
        # Or simpler: a set of (dir_path, filename_lower)
        # But we need to handle existing files too.
        # Let's check `os.path.exists` AND internal set.
        self.seen_targets = set()
        
        # Pre-populate seen_targets with existing files to avoid overwriting files we are not touching
        # This is expensive for huge dirs, but safer.
        # Alternatively, we just check os.path.exists for every new name.
        # But we also need to check against OTHER new names being proposed in this batch.
        
        total = len(files)
        for i, file_path in enumerate(files):
            try:
                item = self._analyze_single_file(file_path)
                if item:
                    self.analyzed_files.append(item)
            except Exception as e:
                self.skipped.append((file_path, str(e)))
            
            if progress_callback:
                progress_callback(i + 1, total)

    def _analyze_single_file(self, file_path):
        date_taken = None
        source = None
        
        # Priority order for inferring photo date/time:
        # 1. EXIF DateTimeOriginal / DateTimeDigitized
        # 2. Filename date/time or timestamp
        # 3. EXIF ImageIFD.DateTime (Modify Date)
        # 4. File System "Create time"
        
        # Step 1: Try EXIF (DateTimeOriginal / DateTimeDigitized) first
        date_taken, source = self.get_date_from_exif(file_path, high_priority_only=True)
        
        # Step 2: If no EXIF date, try Filename
        if not date_taken:
            date_taken, source = self.get_date_from_filename(os.path.basename(file_path))
            
        # Step 3: If still nothing, try Generic EXIF (ImageIFD.DateTime)
        if not date_taken:
            date_taken, source = self.get_date_from_exif(file_path, high_priority_only=False)
            
        # Step 4: File Stat
        if not date_taken:
            date_taken, source = self.get_date_from_stat(file_path)
            
        if not date_taken:
            self.skipped.append((file_path, "Could not infer date"))
            return None

        # Determine new name
        current_basename = os.path.basename(file_path)
        dir_name = os.path.dirname(file_path)
        
        base_new_name = self._generate_new_name(current_basename, date_taken)
        
        # Check if file is already correct
        # Condition: 
        # 1. Filename matches new format
        # 2. EXIF has date (if supported)
        
        is_filename_correct = (current_basename == base_new_name)
        
        # Check EXIF status
        # We need to know if EXIF is present/valid matching the date
        has_valid_exif = False
        exif_date, _ = self.get_date_from_exif(file_path, high_priority_only=False)
        
        # Compare dates with tolerance? Or just existence?
        # User said: "Files where filename and EXIF both meet requirements should not be displayed"
        # So if filename is correct AND EXIF matches (or is present), skip.
        
        if exif_date:
            # If we have an EXIF date, is it close to the inferred date?
            # If inferred from filename, EXIF might differ slightly or be same.
            # If they differ significantly, maybe we should still list it to fix EXIF?
            # But user said "meet requirements".
            # Requirement 4: "Supplement if EXIF missing".
            # So if EXIF is present, we don't need to supplement.
            has_valid_exif = True
        else:
            # If file type doesn't support EXIF (e.g. PNG in some cases, or unknown), we might ignore EXIF req?
            # But for JPG, if missing, we need to add.
            ext = os.path.splitext(file_path)[1].lower()
            if ext not in ['.jpg', '.jpeg', '.tiff', '.webp']:
                has_valid_exif = True # Treat as valid/irrelevant for unsupported types
        
        if is_filename_correct and has_valid_exif:
            return None # Skip listing

        # Collision Resolution (Proactive)
        final_new_name = base_new_name
        counter = 1
        base, ext = os.path.splitext(base_new_name)
        
        # Limit infinite loops
        while counter < 1000:
            full_new_path = os.path.join(dir_name, final_new_name)
            collision = False
            
            # Check 1: Does it exist on disk?
            # Case insensitive check for safety on macOS
            if os.path.exists(full_new_path):
                # If it's the same file (same inode/path), it's not a collision unless we are changing case?
                if os.path.abspath(full_new_path).lower() != os.path.abspath(file_path).lower():
                    collision = True
            
            # Check 2: Have we already assigned this name to another file in this batch?
            key = (dir_name, final_new_name.lower())
            if key in self.seen_targets:
                collision = True
            
            if not collision:
                break
            
            final_new_name = f"{base}_{counter}{ext}"
            counter += 1
            
        # Register this name as taken
        self.seen_targets.add((dir_name, final_new_name.lower()))
        
        return {
            "path": file_path,
            "original_name": current_basename,
            "new_name": final_new_name,
            "date": date_taken,
            "source": source,
            "update_exif": not has_valid_exif # Only update if missing
        }

    def _generate_new_name(self, original_name, date_taken):
        # Desired Format: YYYYMMDDHHmmss
        date_str = date_taken.strftime("%Y%m%d_%H%M%S")
        base, ext = os.path.splitext(original_name)
        
        # User requirement:
        # 1. Filename should contain only one datetime.
        # 2. Filename should contain non-datetime parts of original name.
        # 3. Format: YYYYMMDDHHmmss
        
        # Strategy:
        # 1. Identify and remove ALL existing date/time patterns from 'base'.
        # 2. Clean up resulting string (remove double underscores, leading/trailing separators).
        # 3. Prepend new date_str.
        
        # Regexes for removal:
        removal_patterns = [
            r'\d{4}[-_]?\d{2}[-_]?\d{2}[-_ ]?\d{2}[-_.:]?\d{2}[-_.:]?\d{2}', # YYYYMMDD_HHMMSS etc
            r'\d{4}[-_]?\d{2}[-_]?\d{2}', # YYYYMMDD
            r'1\d{9}|1\d{12}', # Timestamp
        ]
        
        cleaned_base = base
        for pat in removal_patterns:
            cleaned_base = re.sub(pat, '', cleaned_base)
        
        # Special case: The timestamp removal logic above might leave "00" if the timestamp was 1672531200
        # Wait, 1672531200 matches 1\d{9}.
        # Why did it fail? "1672531200_pic.jpg" -> "00_pic.jpg"?
        # 1672531200 is 10 digits. 
        # 1\d{9} matches 10 digits starting with 1.
        # Maybe it matched partially?
        # 1672531200 -> 10 digits.
        # Ah, re.sub replaces non-overlapping occurrences.
        # If I have 1672531200, it is 10 digits.
        # Wait, maybe it matched 16725312 (8 digits + 1) -> 9?
        # 1\d{9} is 1 digit '1' + 9 digits. Total 10.
        
        # Let's debug why 1672531200 left 00.
        # 1672531200.
        # If pattern is 1\d{9}, it matches 1672531200 exactly.
        # Maybe the previous pattern `\d{4}[-_]?\d{2}[-_]?\d{2}` matched `16725312` (YYYYMMDD)?
        # 1672-53-12 is invalid date but regex is dumb.
        # 16725312 matches \d{8} (\d{4}\d{2}\d{2}).
        # So 1672531200 -> 16725312 removed -> 00 remains.
        # Correct! The greedy YYYYMMDD pattern matched the start of the timestamp.
        
        # Solution: Sort patterns by length (longest first) or be more specific.
        # Timestamp (10-13) is often longer than YYYYMMDD (8).
        # YYYYMMDD_HHMMSS (15) is longest.
        
        # Let's reorder:
        # 1. YYYYMMDD_HHMMSS
        # 2. Timestamp (10-13 digits)
        # 3. YYYYMMDD
        
        removal_patterns = [
            r'\d{4}[-_]?\d{2}[-_]?\d{2}[-_ ]?\d{2}[-_.:]?\d{2}[-_.:]?\d{2}', # YYYYMMDD_HHMMSS (approx 14-15 chars)
            r'1\d{9}|1\d{12}', # Timestamp (10 or 13 chars)
            r'\d{4}[-_]?\d{2}[-_]?\d{2}', # YYYYMMDD (8 chars)
        ]
        
        cleaned_base = base
        for pat in removal_patterns:
            cleaned_base = re.sub(pat, '', cleaned_base)
            
        # Clean up separators
        # Replace multiple underscores/hyphens/spaces with single underscore
        cleaned_base = re.sub(r'[-_.\s]+', '_', cleaned_base)
        # Remove leading/trailing separators
        cleaned_base = cleaned_base.strip('_')
        
        # If cleaned_base is empty (e.g. filename was just a date), then just date_str
        if not cleaned_base:
            return f"{date_str}{ext}"
            
        return f"{date_str}_{cleaned_base}{ext}"

    def apply_changes(self, items, progress_callback=None):
        total = len(items)
        for i, item in enumerate(items):
            file_path = item["path"]
            date_taken = item["date"]
            new_name = item["new_name"]
            
            # 1. Update EXIF
            if item["update_exif"]:
                self._write_exif(file_path, date_taken)
            
            # 2. Rename
            if os.path.basename(file_path) != new_name:
                try:
                    dir_name = os.path.dirname(file_path)
                    new_path = os.path.join(dir_name, new_name)
                    
                    if file_path == new_path:
                        continue

                    # Handle collision
                    counter = 1
                    base, ext = os.path.splitext(new_path)
                    while os.path.exists(new_path):
                        new_path = f"{base}_{counter}{ext}"
                        counter += 1
                    
                    os.rename(file_path, new_path)
                except Exception as e:
                    print(f"Failed to rename {file_path}: {e}")
            
            if progress_callback:
                progress_callback(i + 1, total)

    def _write_exif(self, file_path, date_taken):
        # Format: "YYYY:MM:DD HH:MM:SS"
        date_str = date_taken.strftime("%Y:%m:%d %H:%M:%S")
        
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.tiff', '.webp']:
            return

        try:
            exif_dict = piexif.load(file_path)
        except Exception:
            exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}

        try:
            exif_dict['Exif'][piexif.ExifIFD.DateTimeOriginal] = date_str.encode('utf-8')
            exif_dict['Exif'][piexif.ExifIFD.DateTimeDigitized] = date_str.encode('utf-8')
            exif_dict['0th'][piexif.ImageIFD.DateTime] = date_str.encode('utf-8')
            
            exif_bytes = piexif.dump(exif_dict)
            piexif.insert(exif_bytes, file_path)
        except Exception as e:
            print(f"Error writing EXIF to {file_path}: {e}")

# Keep main for CLI usage if needed, but it needs updates to match new class structure
# For now, we focus on GUI usage, but let's provide a basic CLI wrapper for compatibility
def main():
    parser = argparse.ArgumentParser(description="Organize photos by date.")
    parser.add_argument("directory", help="Target directory")
    parser.add_argument(
        "--exclude-dirs",
        help="Comma-separated list of directory names to skip when scanning",
        default=','.join(PhotoOrganizer._DEFAULT_EXCLUDE)
    )
    args = parser.parse_args()
    
    print("This script is now designed to be used with the GUI. Running a quick scan/rename model for CLI.")
    organizer = PhotoOrganizer(args.directory, dry_run=False, exclude_dirs=args.exclude_dirs)
    files = organizer.scan_directory()
    organizer.analyze_files(files)
    # apply all inferred changes immediately
    organizer.apply_changes(organizer.analyzed_files)

if __name__ == "__main__":
    main()
