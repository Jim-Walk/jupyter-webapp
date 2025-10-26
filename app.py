from flask import Flask, render_template, request, jsonify, flash, redirect, url_for
import os
import json
from werkzeug.utils import secure_filename
from utils.notebook_executor import NotebookExecutor

app = Flask(__name__)
app.config['SECRET_KEY'] = 'jupyter-notebook-executor-secret-key'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'notebooks'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize notebook executor
executor = NotebookExecutor(timeout=60, memory_limit_mb=512)

def allowed_file(filename):
    """Check if uploaded file has allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() == 'ipynb'

@app.route('/')
def index():
    """Main page with upload and paste options."""
    return render_template('index.html')

@app.route('/execute', methods=['POST'])
def execute_notebook():
    """Handle notebook execution from file upload or JSON paste."""
    try:
        notebook_content = None
        source_type = None
        
        # Check if it's a file upload
        if 'notebook_file' in request.files:
            file = request.files['notebook_file']
            if file.filename != '' and allowed_file(file.filename):
                try:
                    notebook_content = file.read().decode('utf-8')
                    source_type = 'file'
                except UnicodeDecodeError:
                    return jsonify({
                        'success': False,
                        'error': 'File must be a valid UTF-8 encoded text file'
                    })
        
        # Check if it's JSON paste
        elif 'notebook_json' in request.form:
            notebook_json = request.form['notebook_json'].strip()
            if notebook_json:
                notebook_content = notebook_json
                source_type = 'json'
        
        if not notebook_content:
            return jsonify({
                'success': False,
                'error': 'Please provide a notebook file or paste notebook JSON'
            })
        
        # Validate notebook
        is_valid, notebook_dict, validation_error = executor.validate_notebook(notebook_content)
        
        if not is_valid:
            return jsonify({
                'success': False,
                'error': f'Invalid notebook: {validation_error}'
            })
        
        # Execute notebook
        success, html_output, execution_error = executor.execute_notebook(
            notebook_dict, 
            install_missing_packages=True
        )
        
        if success:
            return render_template('result.html', 
                                 notebook_html=html_output,
                                 source_type=source_type)
        else:
            return jsonify({
                'success': False,
                'error': f'Execution failed: {execution_error}'
            })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        })

@app.route('/api/execute', methods=['POST'])
def api_execute_notebook():
    """API endpoint for notebook execution."""
    try:
        data = request.get_json()
        
        if not data or 'notebook' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing notebook data in request'
            })
        
        notebook_content = data['notebook']
        
        # Validate notebook
        is_valid, notebook_dict, validation_error = executor.validate_notebook(notebook_content)
        
        if not is_valid:
            return jsonify({
                'success': False,
                'error': f'Invalid notebook: {validation_error}'
            })
        
        # Execute notebook
        success, html_output, execution_error = executor.execute_notebook(
            notebook_dict, 
            install_missing_packages=data.get('install_packages', True)
        )
        
        if success:
            return jsonify({
                'success': True,
                'html_output': html_output
            })
        else:
            return jsonify({
                'success': False,
                'error': f'Execution failed: {execution_error}'
            })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        })

@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'jupyter-notebook-executor'})

@app.errorhandler(413)
def too_large(e):
    """Handle file too large error."""
    return jsonify({
        'success': False,
        'error': 'File too large. Maximum size is 16MB.'
    }), 413

@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors."""
    return jsonify({
        'success': False,
        'error': 'Internal server error occurred'
    }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
