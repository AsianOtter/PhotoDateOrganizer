import piexif
from datetime import datetime
from PIL import Image

def get_date_from_exif(file_path):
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
            
        # DateTime in 0th IFD
        if piexif.ImageIFD.DateTime in exif_dict['0th']:
            date_str = exif_dict['0th'][piexif.ImageIFD.DateTime].decode('utf-8')
            return datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S"), "EXIF: Image DateTime"
            
    except Exception:
        pass
    return None, None

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python exif_datetime.py <image_path>")
        sys.exit(1)
        
    file_path = sys.argv[1]
    date, source = get_date_from_exif(file_path)
    if date:
        print(f"Date found: {date} ({source})")
    else:
        print("No date found in EXIF data")