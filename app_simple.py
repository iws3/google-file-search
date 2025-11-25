"""
Simple demonstration of Google File Search API
This version uses a simplified approach to demonstrate the concept
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google import genai
from google.genai import types
import os
import time
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder='static')
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx', 'doc', 'json', 'md', 'py', 'js', 'html', 'css'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize Google GenAI client
api_key = os.getenv('GOOGLE_API_KEY')
if not api_key:
    raise ValueError("GOOGLE_API_KEY not found in environment variables")

client = genai.Client(api_key=api_key)

# Simple in-memory storage for uploaded files
uploaded_files = []
current_store = {
    'name': 'Default Store',
    'files': [],
    'created': True
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    """Serve static files"""
    return send_from_directory('static', filename)

@app.route('/api/create-store', methods=['POST'])
def create_store():
    """Create a new knowledge base (simplified)"""
    try:
        data = request.json
        store_name = data.get('name', 'My Knowledge Base')
        
        # Update the current store
        current_store['name'] = store_name
        current_store['files'] = []
        current_store['created'] = True
        
        return jsonify({
            'success': True,
            'store_id': 'default-store',
            'store_name': store_name
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload a file and process it"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'File type not allowed'}), 400
        
        # Save file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Read file content based on type
        content = ""
        file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        
        if file_ext == 'pdf':
            # Extract text from PDF
            try:
                import PyPDF2
                with open(filepath, 'rb') as pdf_file:
                    pdf_reader = PyPDF2.PdfReader(pdf_file)
                    for page in pdf_reader.pages:
                        content += page.extract_text() + "\n"
            except Exception as e:
                print(f"Error reading PDF: {e}")
                content = f"[PDF file - could not extract text: {str(e)}]"
        else:
            # Read as text file
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
            except Exception as e:
                print(f"Error reading file: {e}")
                content = f"[Could not read file: {str(e)}]"
        
        # Store file info
        file_info = {
            'name': filename,
            'size': os.path.getsize(filepath),
            'uploaded_at': time.time(),
            'content': content[:10000]  # Store first 10000 chars
        }
        
        current_store['files'].append(file_info)
        
        return jsonify({
            'success': True,
            'file': {
                'name': filename,
                'size': file_info['size'],
                'uploaded_at': file_info['uploaded_at']
            },
            'message': f'File "{filename}" uploaded successfully'
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/search', methods=['POST'])
def search():
    """Search across uploaded documents using Gemini"""
    try:
        data = request.json
        query = data.get('query', '')
        
        if not query:
            return jsonify({'success': False, 'error': 'No query provided'}), 400
        
        if not current_store['files']:
            return jsonify({'success': False, 'error': 'No files uploaded yet'}), 400
        
        # Combine all file contents
        combined_context = "\n\n---\n\n".join([
            f"File: {f['name']}\n{f['content']}" 
            for f in current_store['files']
        ])
        
        # Create prompt with context
        prompt = f"""Based on the following documents, please answer the question.

Documents:
{combined_context}

Question: {query}

Please provide a detailed answer based on the documents above. If the information is not in the documents, say so."""
        
        # Generate response using Gemini
        response = client.models.generate_content(
            model="gemini-2.5-pro",
            contents=prompt
        )
        
        answer = response.text
        
        # Create simple citations (which files were used)
        citations = [{'title': f['name'], 'text': f['content'][:200] + '...'} 
                    for f in current_store['files']]
        
        return jsonify({
            'success': True,
            'answer': answer,
            'citations': citations,
            'query': query
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/store-info/<store_id>', methods=['GET'])
def store_info(store_id):
    """Get store information"""
    try:
        return jsonify({
            'success': True,
            'store': {
                'id': 'default-store',
                'name': current_store['name'],
                'files': [{'name': f['name'], 'size': f['size'], 'uploaded_at': f['uploaded_at']} 
                         for f in current_store['files']],
                'file_count': len(current_store['files']),
                'created_at': time.time()
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Google File Search Demo Starting...")
    print(f"📁 Upload folder: {UPLOAD_FOLDER}")
    print(f"🔑 API Key configured: {'Yes' if api_key else 'No'}")
    print("🌐 Server running on http://localhost:5000")
    print("\nNOTE: This is a simplified demo using Gemini's context window")
    print("The official File Search API requires SDK version with file_search_stores support")
    app.run(debug=True, port=5000)
