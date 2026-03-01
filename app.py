from flask import Flask, render_template, request, jsonify, send_file
import os
import threading
from photo_organizer import PhotoOrganizer

app = Flask(__name__)

# Global state
organizer = None
grouped_files = {}

def category_sort_key(source):
    """Determine sort priority based on date source"""
    # Priority order:
    # 1. EXIF DateTimeOriginal / DateTimeDigitized
    # 2. Filename date/time / timestamp
    # 3. EXIF Image DateTime
    # 4. File System time
    
    priority_map = {
        "EXIF: DateTimeOriginal": 0,
        "EXIF: DateTimeDigitized": 1,
        # Filename sources
        "Filename: YYYYMMDD_HHMMSS": 2,
        "Filename: YYYY-MM-DD HH.MM.SS": 2,
        "Filename: YYYYMMDD": 2,
        "Filename: Timestamp": 2,
        # Generic EXIF
        "EXIF: Image DateTime": 3,
        # File system
        "File System: Creation Time": 4,
        "File System: Modification Time": 4,
    }
    
    return (priority_map.get(source, 99), source)  # 99 for unknown sources

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/view', methods=['GET'])
def view_file():
    path = request.args.get('path')
    if not path or not os.path.exists(path):
        return "File not found", 404
    # Security check: Ideally we should verify this path is within the scanned directory
    # But for a local single-user tool, we can be lenient.
    return send_file(path)

@app.route('/scan', methods=['POST'])
def scan():
    global organizer, grouped_files
    data = request.json
    directory = data.get('directory')
    # we allow the caller to send an empty string meaning "no directories to
    # exclude"; only the absence of the key should trigger default
    exclude_dirs = data.get('exclude_dirs')
    if isinstance(exclude_dirs, str):
        exclude_dirs = exclude_dirs.strip()
    
    if not directory or not os.path.isdir(directory):
        return jsonify({"error": "Invalid directory"}), 400
        
    organizer = PhotoOrganizer(directory, exclude_dirs=exclude_dirs)
    files = organizer.scan_directory()
    organizer.analyze_files(files)
    
    # Group files
    grouped_files = {}
    for item in organizer.analyzed_files:
        src = item['source']
        if src not in grouped_files:
            grouped_files[src] = []
        # Convert datetime to string for JSON serialization
        item['date_str'] = item['date'].strftime("%Y-%m-%d %H:%M:%S")
        grouped_files[src].append(item)
        
    # Sort categories by priority
    categories = sorted(grouped_files.keys(), key=category_sort_key)
    # Return categories and counts
    summary = [{"name": c, "count": len(grouped_files[c])} for c in categories]
    
    return jsonify({"categories": summary})

@app.route('/files', methods=['GET'])
def get_files():
    category = request.args.get('category')
    page = int(request.args.get('page', 1))
    per_page = 50
    
    if not category or category not in grouped_files:
        return jsonify({"files": [], "total_pages": 0, "current_page": 1})
        
    items = grouped_files[category]
    total_items = len(items)
    total_pages = (total_items + per_page - 1) // per_page
    
    start_idx = (page - 1) * per_page
    end_idx = min(start_idx + per_page, total_items)
    
    return jsonify({
        "files": items[start_idx:end_idx],
        "total_pages": total_pages,
        "current_page": page
    })

@app.route('/apply', methods=['POST'])
def apply_changes():
    data = request.json
    selected_paths = set(data.get('files', []))
    
    if not organizer:
        return jsonify({"error": "No session"}), 400
        
    # Find items to process
    items_to_process = []
    for item in organizer.analyzed_files:
        if item['path'] in selected_paths:
            items_to_process.append(item)
            
    if not items_to_process:
        return jsonify({"message": "No files selected"}), 200
        
    # Apply changes
    try:
        organizer.apply_changes(items_to_process)
        # Update grouped_files (remove processed or update status?)
        # Ideally we should re-scan, but for now let's just return success
        return jsonify({"message": f"Successfully processed {len(items_to_process)} files"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Open browser automatically
    import webbrowser
    threading.Timer(1.0, lambda: webbrowser.open('http://127.0.0.1:5000')).start()
    app.run(port=5000)
