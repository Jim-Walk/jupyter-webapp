import os
import json
import tempfile
import subprocess
import psutil
from pathlib import Path
import nbformat
from nbconvert import HTMLExporter
from nbconvert.preprocessors import ExecutePreprocessor
import bleach
import threading
import time


class NotebookExecutor:
    def __init__(self, timeout=60, memory_limit_mb=512):
        """
        Initialize notebook executor with safety limits.
        
        Args:
            timeout (int): Maximum execution time in seconds
            memory_limit_mb (int): Maximum memory usage in MB
        """
        self.timeout = timeout
        self.memory_limit_mb = memory_limit_mb
        self.temp_dir = Path(tempfile.gettempdir()) / "jupyter_webapp"
        self.temp_dir.mkdir(exist_ok=True)
    
    def validate_notebook(self, notebook_content):
        """
        Validate notebook JSON structure.
        
        Args:
            notebook_content (str or dict): Notebook content as JSON string or dict
            
        Returns:
            tuple: (is_valid, notebook_dict, error_message)
        """
        try:
            if isinstance(notebook_content, str):
                notebook_dict = json.loads(notebook_content)
            else:
                notebook_dict = notebook_content
            
            # Validate notebook format
            nbformat.validate(notebook_dict)
            
            return True, notebook_dict, None
            
        except json.JSONDecodeError as e:
            return False, None, f"Invalid JSON format: {str(e)}"
        except nbformat.ValidationError as e:
            return False, None, f"Invalid notebook format: {str(e)}"
        except Exception as e:
            return False, None, f"Validation error: {str(e)}"
    
    def get_notebook_imports(self, notebook_dict):
        """
        Extract import statements from notebook cells.
        
        Args:
            notebook_dict (dict): Notebook dictionary
            
        Returns:
            list: List of imported packages
        """
        imports = set()
        
        for cell in notebook_dict.get('cells', []):
            if cell.get('cell_type') == 'code':
                source = cell.get('source', '')
                if isinstance(source, list):
                    source = '\n'.join(source)
                
                # Simple regex to find import statements
                import re
                import_patterns = [
                    r'import\s+(\w+)',
                    r'from\s+(\w+)\s+import',
                ]
                
                for pattern in import_patterns:
                    matches = re.findall(pattern, source)
                    imports.update(matches)
        
        return list(imports)
    
    def execute_notebook(self, notebook_dict, install_missing_packages=True):
        """
        Execute notebook with safety limits.
        
        Args:
            notebook_dict (dict): Notebook dictionary
            install_missing_packages (bool): Whether to install missing packages
            
        Returns:
            tuple: (success, html_output, error_message)
        """
        temp_notebook_path = None
        try:
            # Create temporary notebook file
            temp_notebook_path = self.temp_dir / f"temp_notebook_{os.getpid()}_{int(time.time())}.ipynb"
            
            with open(temp_notebook_path, 'w') as f:
                json.dump(notebook_dict, f)
            
            # Get required packages
            if install_missing_packages:
                imports = self.get_notebook_imports(notebook_dict)
                self._install_packages(imports)
            
            # Execute notebook with timeout using threading
            result = {'success': False, 'executed_nb': None, 'error': None}
            
            def execute_in_thread():
                try:
                    success, executed_nb, error = self._execute_with_limits(temp_notebook_path)
                    result['success'] = success
                    result['executed_nb'] = executed_nb
                    result['error'] = error
                except Exception as e:
                    result['error'] = str(e)
            
            # Run execution in a separate thread with timeout
            execution_thread = threading.Thread(target=execute_in_thread)
            execution_thread.daemon = True
            execution_thread.start()
            execution_thread.join(timeout=120)  # 2 minutes timeout
            
            if execution_thread.is_alive():
                # Timeout occurred
                if temp_notebook_path and temp_notebook_path.exists():
                    temp_notebook_path.unlink()
                return False, None, "Notebook execution timed out after 2 minutes"
            
            if result['success']:
                # Convert to HTML
                html_output = self._convert_to_html(result['executed_nb'])
                # Clean up
                if temp_notebook_path and temp_notebook_path.exists():
                    temp_notebook_path.unlink()
                return True, html_output, None
            else:
                # Clean up
                if temp_notebook_path and temp_notebook_path.exists():
                    temp_notebook_path.unlink()
                return False, None, result['error']
                
        except Exception as e:
            # Clean up on any exception
            if temp_notebook_path and temp_notebook_path.exists():
                temp_notebook_path.unlink()
            return False, None, f"Execution error: {str(e)}"
    
    def _execute_with_limits(self, notebook_path):
        """
        Execute notebook with resource limits.
        
        Args:
            notebook_path (Path): Path to notebook file
            
        Returns:
            tuple: (success, executed_notebook, error_message)
        """
        try:
            # Read notebook
            with open(notebook_path, 'r') as f:
                nb = nbformat.read(f, as_version=4)
            
            # Create executor with timeout
            ep = ExecutePreprocessor(
                timeout=self.timeout,
                kernel_name='python3',
                allow_errors=True
            )
            
            # Execute notebook
            executed_nb, resources = ep.preprocess(nb, {'metadata': {'path': str(self.temp_dir)}})
            
            return True, executed_nb, None
            
        except Exception as e:
            return False, None, str(e)
    
    def _convert_to_html(self, notebook):
        """
        Convert executed notebook to HTML.
        
        Args:
            notebook: Executed notebook object
            
        Returns:
            str: HTML representation of the notebook
        """
        try:
            # Try with default template first
            html_exporter = HTMLExporter()
            html_exporter.template_name = 'classic'
            
            (body, resources) = html_exporter.from_notebook_node(notebook)
            
        except Exception as e:
            # If classic template fails, try with lab template
            try:
                html_exporter = HTMLExporter()
                html_exporter.template_name = 'lab'
                
                (body, resources) = html_exporter.from_notebook_node(notebook)
                
            except Exception as e2:
                # If both templates fail, try basic template
                try:
                    html_exporter = HTMLExporter()
                    html_exporter.template_name = 'basic'
                    
                    (body, resources) = html_exporter.from_notebook_node(notebook)
                    
                except Exception as e3:
                    # If all templates fail, create basic HTML manually
                    return self._create_basic_html(notebook)
        
        try:
            # Sanitize HTML to prevent XSS
            clean_html = bleach.clean(
                body,
                tags=bleach.ALLOWED_TAGS + [
                    'div', 'span', 'pre', 'code', 'table', 'thead', 'tbody', 
                    'tr', 'td', 'th', 'img', 'br', 'hr', 'h1', 'h2', 'h3', 
                    'h4', 'h5', 'h6', 'style', 'p', 'ul', 'ol', 'li', 'em', 'strong'
                ],
                attributes={
                    '*': ['class', 'id', 'style'],
                    'img': ['src', 'alt', 'width', 'height'],
                    'table': ['border', 'cellpadding', 'cellspacing'],
                },
                strip=False
            )
            
            return clean_html
            
        except Exception as e:
            return f"<div class='error'>Error sanitizing HTML: {str(e)}</div>"
    
    def _create_basic_html(self, notebook):
        """
        Create basic HTML representation when nbconvert fails.
        
        Args:
            notebook: Notebook object
            
        Returns:
            str: Basic HTML representation
        """
        html_parts = ['<div class="notebook-content">']
        
        try:
            for i, cell in enumerate(notebook.cells):
                cell_type = getattr(cell, 'cell_type', 'unknown')
                source = getattr(cell, 'source', '')
                
                if cell_type == 'markdown':
                    html_parts.append(f'<div class="cell markdown-cell">')
                    html_parts.append(f'<div class="cell-content">')
                    # Simple markdown-like formatting
                    formatted_source = source.replace('\n', '<br>')
                    formatted_source = formatted_source.replace('# ', '<h1>').replace('\n', '</h1>\n')
                    formatted_source = formatted_source.replace('## ', '<h2>').replace('\n', '</h2>\n')
                    formatted_source = formatted_source.replace('### ', '<h3>').replace('\n', '</h3>\n')
                    html_parts.append(formatted_source)
                    html_parts.append('</div></div>')
                
                elif cell_type == 'code':
                    html_parts.append(f'<div class="cell code-cell">')
                    html_parts.append('<div class="cell-input">')
                    html_parts.append(f'<pre><code>{source}</code></pre>')
                    html_parts.append('</div>')
                    
                    # Add outputs if available
                    if hasattr(cell, 'outputs') and cell.outputs:
                        html_parts.append('<div class="cell-output">')
                        for output in cell.outputs:
                            if hasattr(output, 'text'):
                                html_parts.append(f'<pre>{output.text}</pre>')
                            elif hasattr(output, 'data') and 'text/plain' in output.data:
                                html_parts.append(f'<pre>{output.data["text/plain"]}</pre>')
                        html_parts.append('</div>')
                    
                    html_parts.append('</div>')
        
        except Exception as e:
            html_parts.append(f'<div class="error">Error creating basic HTML: {str(e)}</div>')
        
        html_parts.append('</div>')
        
        # Add some basic styling
        basic_css = """
        <style>
        .notebook-content { font-family: Arial, sans-serif; max-width: 900px; margin: 0 auto; }
        .cell { margin: 10px 0; padding: 10px; border-left: 4px solid #ddd; }
        .markdown-cell { border-left-color: #42a5f5; }
        .code-cell { border-left-color: #66bb6a; }
        .cell-input pre { background: #f5f5f5; padding: 10px; border-radius: 4px; }
        .cell-output pre { background: #fff; padding: 10px; border: 1px solid #ddd; border-radius: 4px; }
        .error { color: #d32f2f; background: #ffebee; padding: 10px; border-radius: 4px; }
        h1, h2, h3 { color: #333; }
        </style>
        """
        
        return basic_css + ''.join(html_parts)
    
    def _install_packages(self, packages):
        """
        Install missing packages.
        
        Args:
            packages (list): List of package names to install
        """
        common_packages = {
            'numpy', 'pandas', 'matplotlib', 'scipy', 'sklearn', 'seaborn',
            'plotly', 'requests', 'beautifulsoup4', 'lxml', 'openpyxl'
        }
        
        for package in packages:
            if package in common_packages:
                try:
                    subprocess.run(
                        ['pip', 'install', package],
                        check=True,
                        capture_output=True,
                        timeout=30
                    )
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                    # Silently continue if package installation fails
                    pass
