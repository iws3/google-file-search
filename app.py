from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google import genai
from google.genai import types
import os
import time
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
import json

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder='static')
CORS(app)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx', 'doc', 'json', 'md', 'py', 'js', 'html', 'css', 'java', 'cpp', 'c', 'go', 'rs'}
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

# Global store for file search stores
file_search_stores = {}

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
    """Create a new File Search store"""
    try:
        data = request.json
        store_name = data.get('name', 'My Knowledge Base')
        
        # Create the File Search store
        file_search_store = client.file_search_stores.create(
            config={'display_name': store_name}
        )
        
        store_id = file_search_store.name
        file_search_stores[store_id] = {
            'name': store_name,
            'store_object': file_search_store,
            'files': [],
            'created_at': time.time()
        }
        
        return jsonify({
            'success': True,
            'store_id': store_id,
            'store_name': store_name
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error creating store: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/list-stores', methods=['GET'])
def list_stores():
    """List all File Search stores"""
    try:
        stores = []
        for store_id, store_data in file_search_stores.items():
            stores.append({
                'id': store_id,
                'name': store_data['name'],
                'file_count': len(store_data['files']),
                'created_at': store_data['created_at']
            })
        return jsonify({'success': True, 'stores': stores})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Upload a file to a File Search store"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        
        file = request.files['file']
        store_id = request.form.get('store_id')
        
        if not store_id or store_id not in file_search_stores:
            return jsonify({'success': False, 'error': 'Invalid store ID'}), 400
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'success': False, 'error': 'File type not allowed'}), 400
        
        # Save file temporarily
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Upload to File Search store
        store_data = file_search_stores[store_id]
        operation = client.file_search_stores.upload_to_file_search_store(
            file=filepath,
            file_search_store_name=store_data['store_object'].name,
            config={'display_name': filename}
        )
        
        # Wait for import to complete
        max_wait = 60  # 60 seconds timeout
        start_time = time.time()
        while not operation.done:
            if time.time() - start_time > max_wait:
                return jsonify({'success': False, 'error': 'Upload timeout'}), 500
            time.sleep(2)
            operation = client.operations.get(operation)
        
        # Add file to store's file list
        file_info = {
            'name': filename,
            'size': os.path.getsize(filepath),
            'uploaded_at': time.time()
        }
        store_data['files'].append(file_info)
        
        # Clean up temporary file
        os.remove(filepath)
        
        return jsonify({
            'success': True,
            'file': file_info,
            'message': f'File "{filename}" uploaded successfully'
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/search', methods=['POST'])
def search():
    """Search across File Search store"""
    try:
        data = request.json
        query = data.get('query', '')
        store_id = data.get('store_id')
        
        if not query:
            return jsonify({'success': False, 'error': 'No query provided'}), 400
        
        if not store_id or store_id not in file_search_stores:
            return jsonify({'success': False, 'error': 'Invalid store ID'}), 400
        
        store_data = file_search_stores[store_id]
        
        # Generate content with File Search
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp",
            contents=query,
            config=types.GenerateContentConfig(
                tools=[
                    types.Tool(
                        file_search=types.FileSearch(
                            file_search_store_names=[store_data['store_object'].name]
                        )
                    )
                ]
            )
        )
        
        # Extract response and citations
        answer = response.text
        citations = []
        
        if hasattr(response, 'candidates') and len(response.candidates) > 0:
            candidate = response.candidates[0]
            if hasattr(candidate, 'grounding_metadata') and candidate.grounding_metadata:
                grounding = candidate.grounding_metadata
                if hasattr(grounding, 'grounding_chunks'):
                    for chunk in grounding.grounding_chunks:
                        if hasattr(chunk, 'retrieved_context'):
                            citations.append({
                                'text': chunk.retrieved_context.text if hasattr(chunk.retrieved_context, 'text') else '',
                                'title': chunk.retrieved_context.title if hasattr(chunk.retrieved_context, 'title') else 'Unknown'
                            })
        
        return jsonify({
            'success': True,
            'answer': answer,
            'citations': citations,
            'query': query
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/store-info/<store_id>', methods=['GET'])
def store_info(store_id):
    """Get information about a specific store"""
    try:
        if store_id not in file_search_stores:
            return jsonify({'success': False, 'error': 'Store not found'}), 404
        
        store_data = file_search_stores[store_id]
        return jsonify({
            'success': True,
            'store': {
                'id': store_id,
                'name': store_data['name'],
                'files': store_data['files'],
                'file_count': len(store_data['files']),
                'created_at': store_data['created_at']
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Google File Search API Server Starting...")
    print(f"📁 Upload folder: {UPLOAD_FOLDER}")
    print(f"🔑 API Key configured: {'Yes' if api_key else 'No'}")
    print("🌐 Server running on http://localhost:5000")
    app.run(debug=True, port=5000)
