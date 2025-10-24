import os
import re
import zipfile
import shutil
import tempfile
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, send_file, send_from_directory, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from PyPDF2 import PdfReader

app = Flask(__name__)

# Store uploads in system temp directory to avoid triggering Flask reloader
UPLOAD_ROOT = os.path.join(tempfile.gettempdir(), "snap_disclosure_uploads")
os.makedirs(UPLOAD_ROOT, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_ROOT
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://localhost:8082",
    "http://127.0.0.1:8082",
]

# Enable CORS for React frontend (allow Clerk headers + credentials)
CORS(
    app,
    resources={r"/*": {"origins": ALLOWED_ORIGINS}},
    supports_credentials=True,
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

last_extract_path = None

# -------------------------------
# Helper functions
# -------------------------------

def summarize_text(text, max_points=3, max_full_chars=6000):
    """Create bullet points and a longer summary from supplied text."""
    if not text:
        return [], ""

    # Normalize whitespace
    normalized = re.sub(r'\s+', ' ', text).strip()
    if not normalized:
        return [], ""

    # Split on sentence boundaries for bullet points
    candidates = re.split(r'(?<=[.!?])\s+', normalized)
    summary_points = []
    for candidate in candidates:
        cleaned = candidate.strip()
        if not cleaned:
            continue
        summary_points.append(cleaned[:240].rstrip())
        if len(summary_points) >= max_points:
            break

    full_summary = normalized[:max_full_chars].strip()
    return summary_points, full_summary


def derive_title(raw_text, fallback):
    """Derive a title from the first meaningful snippet of text."""
    if not raw_text:
        return fallback

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    candidate = lines[0] if lines else ""

    if len(candidate) < 15:
        normalized = re.sub(r'\s+', ' ', raw_text).strip()
        sentences = re.split(r'(?<=[.!?])\s+', normalized)
        candidate = sentences[0] if sentences else fallback

    candidate = candidate.strip() or fallback
    return (candidate[:140] + "…") if len(candidate) > 140 else candidate


def extract_summary(file_path, fallback_name):
    """Return summary and full content snippets for supported file types."""
    ext = file_path.rsplit('.', 1)[-1].lower() if '.' in file_path else ''
    raw_text = ""
    try:
        if ext == 'pdf':
            pdf_text = []
            with open(file_path, 'rb') as f:
                reader = PdfReader(f)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        pdf_text.append(page_text)
            raw_text = "\n".join(pdf_text)
        elif ext in ['txt', 'md', 'csv', 'json']:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                raw_text = f.read()
    except Exception:
        raw_text = ""

    title = derive_title(raw_text, fallback_name)
    summary_points, full_summary = summarize_text(raw_text)
    return title, summary_points, full_summary


def list_files_recursively(folder_path):
    """Return list of files with name, relative path, size"""
    files_list = []
    for root, dirs, files in os.walk(folder_path):
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, folder_path)
            size = os.path.getsize(full_path)
            title, summary_points, full_summary = extract_summary(full_path, file)
            files_list.append({
                'name': file,
                'title': title,
                'path': rel_path.replace('\\', '/'),
                'size': size,
                'summary': summary_points,
                'fullSummary': full_summary
            })
    return files_list

def read_file_content(file_path):
    """Return content of file based on extension"""
    ext = file_path.rsplit('.',1)[-1].lower()
    try:
        if ext in ['txt','py','csv','json','md','js']:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        elif ext == 'pdf':
            pdf_text = ""
            with open(file_path,'rb') as f:
                reader = PdfReader(f)
                for page in reader.pages:
                    pdf_text += page.extract_text() + "\n"
            return pdf_text
        else:
            return "Preview not available for this file type."
    except Exception as e:
        return f"Error reading file: {str(e)}"

# -------------------------------
# Routes
# -------------------------------

@app.route('/api/upload', methods=['POST'])
def api_upload():
    """API endpoint for React frontend - returns JSON"""
    global last_extract_path

    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400

        uploaded_file = request.files['file']
        if uploaded_file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400

        filename = secure_filename(uploaded_file.filename)
        temp_file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        uploaded_file.save(temp_file_path)

        # Extract folder
        extract_path = tempfile.mkdtemp(dir=app.config['UPLOAD_FOLDER'])
        if zipfile.is_zipfile(temp_file_path):
            with zipfile.ZipFile(temp_file_path, 'r') as zip_ref:
                zip_ref.extractall(extract_path)
            os.remove(temp_file_path)
        else:
            os.makedirs(extract_path, exist_ok=True)
            shutil.move(temp_file_path, os.path.join(extract_path, filename))

        last_extract_path = extract_path
        files_data = list_files_recursively(extract_path)

        return jsonify({
            'success': True,
            'message': 'File uploaded and processed successfully',
            'files': files_data,
            'extract_path': extract_path
        }), 200

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/', methods=['GET','POST'])
def index():
    global last_extract_path
    files_data = []
    if request.method == 'POST':
        if 'file' not in request.files:
            return redirect(request.url)
        uploaded_file = request.files['file']
        if uploaded_file.filename == '':
            return redirect(request.url)

        filename = secure_filename(uploaded_file.filename)
        temp_file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        uploaded_file.save(temp_file_path)

        # Extract folder
        extract_path = tempfile.mkdtemp(dir=app.config['UPLOAD_FOLDER'])
        if zipfile.is_zipfile(temp_file_path):
            with zipfile.ZipFile(temp_file_path, 'r') as zip_ref:
                zip_ref.extractall(extract_path)
            os.remove(temp_file_path)
        else:
            os.makedirs(extract_path, exist_ok=True)
            shutil.move(temp_file_path, os.path.join(extract_path, filename))

        last_extract_path = extract_path
        files_data = list_files_recursively(extract_path)

    return render_template('index.html', files=files_data)

@app.route('/download-zip')
def download_zip():
    global last_extract_path
    if not last_extract_path or not os.path.exists(last_extract_path):
        return redirect(url_for('index'))

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    zip_filename = os.path.join(app.config['UPLOAD_FOLDER'], f"extracted_files_{timestamp}.zip")
    shutil.make_archive(zip_filename.replace('.zip',''), 'zip', last_extract_path)

    return send_file(zip_filename, as_attachment=True)

@app.route('/files/<path:file_path>')
def serve_file(file_path):
    """Serve files for PDF viewing."""
    global last_extract_path
    full_path = os.path.join(last_extract_path, file_path)
    if not os.path.exists(full_path):
        return "File not found.", 404
    return send_from_directory(last_extract_path, file_path)

@app.route('/view/<path:file_path>')
def view_file(file_path):
    global last_extract_path
    full_path = os.path.join(last_extract_path, file_path)
    if not os.path.exists(full_path):
        return "File not found.", 404

    ext = file_path.rsplit('.',1)[-1].lower()

    if ext == 'pdf':
        # PDF embedded via iframe
        return render_template('view_file.html', file_name=file_path, pdf_path=file_path, ext=ext, content=None)
    else:
        content = read_file_content(full_path)
        return render_template('view_file.html', file_name=file_path, content=content, ext=ext, pdf_path=None)

# Optional cleanup
@app.after_request
def remove_old_zips(response):
    for f in os.listdir(app.config['UPLOAD_FOLDER']):
        if f.startswith("extracted_files_") and f.endswith(".zip"):
            path = os.path.join(app.config['UPLOAD_FOLDER'], f)
            try:
                os.remove(path)
            except:
                pass
    return response

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
