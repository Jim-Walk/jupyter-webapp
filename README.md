# Jupyter Notebook Executor Web Application

A Flask-based web application that allows users to upload or paste Jupyter notebooks and execute them safely in a web browser with full output display. Quickly created using Cline so a little overly verbose.

## Features

- **Multiple Input Methods**: Upload `.ipynb` files or paste notebook JSON directly
- **Safe Execution**: Built-in timeout limits and resource constraints to prevent runaway processes
- **Package Management**: Automatic installation of common Python packages (numpy, pandas, matplotlib, etc.)
- **Full Display**: Rich notebook output display similar to Jupyter's interface
- **Responsive Design**: Works seamlessly on desktop and mobile devices
- **Drag & Drop Support**: Easy file upload with drag and drop functionality
- **Real-time Feedback**: Progress indicators and error handling
- **Copy-to-Clipboard**: Easy copying of code blocks from results
- **Print Support**: Clean printing of executed notebooks

## Screenshots

### Main Interface
- Clean, modern interface with tabbed input options
- Drag and drop file upload area
- JSON paste functionality with syntax validation

### Results Display
- Full notebook output with syntax highlighting
- Interactive elements and visualizations preserved
- Easy navigation and code copying

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package installer)

### Quick Setup

1. **Clone or download the project**
   ```bash
   git clone <repository-url>
   cd jupyter-webapp
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Open your browser**
   Navigate to `http://localhost:5000`

## Usage

### Method 1: File Upload

1. Click on the "Upload File" tab
2. Drag and drop your `.ipynb` file onto the upload area, or click "Browse Files"
3. Click "Execute Notebook"
4. Wait for execution to complete and view results

### Method 2: JSON Paste

1. Click on the "Paste JSON" tab
2. Copy the contents of your `.ipynb` file and paste into the text area
3. Click "Execute Notebook"
4. Wait for execution to complete and view results

### Keyboard Shortcuts

- **Ctrl/Cmd + Enter**: Execute notebook
- **Escape**: Clear error messages

## Configuration

### Execution Limits

You can modify the execution limits in `app.py`:

```python
# Initialize notebook executor with custom limits
executor = NotebookExecutor(
    timeout=60,        # Execution timeout in seconds
    memory_limit_mb=512  # Memory limit in MB
)
```

### Supported Packages

The application automatically installs these common packages when needed:
- numpy
- pandas
- matplotlib
- scipy
- sklearn (scikit-learn)
- seaborn
- plotly
- requests
- beautifulsoup4
- lxml
- openpyxl

To add more packages, edit the `common_packages` set in `utils/notebook_executor.py`.

### File Size Limits

Maximum upload size is set to 16MB by default. Modify in `app.py`:

```python
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB
```

## API Usage

The application also provides a REST API endpoint for programmatic access:

### Execute Notebook

**POST** `/api/execute`

**Request Body:**
```json
{
    "notebook": {
        "cells": [...],
        "metadata": {...},
        "nbformat": 4,
        "nbformat_minor": 4
    },
    "install_packages": true
}
```

**Response:**
```json
{
    "success": true,
    "html_output": "<html>...</html>"
}
```

**Error Response:**
```json
{
    "success": false,
    "error": "Error message"
}
```

### Health Check

**GET** `/health`

**Response:**
```json
{
    "status": "healthy",
    "service": "jupyter-notebook-executor"
}
```

## Project Structure

```
jupyter-webapp/
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── README.md                # This file
├── templates/
│   ├── index.html           # Main upload/input page
│   └── result.html          # Notebook execution results page
├── static/
│   ├── css/
│   │   └── style.css        # Custom styling
│   └── js/
│       └── script.js        # Frontend JavaScript
├── notebooks/               # Temporary notebook storage
└── utils/
    ├── __init__.py
    └── notebook_executor.py  # Notebook execution logic
```

## Security Features

- **Input Validation**: Notebook JSON structure validation
- **HTML Sanitization**: Output sanitized to prevent XSS attacks
- **File Type Restrictions**: Only `.ipynb` files accepted
- **Resource Limits**: Execution timeout and memory constraints
- **Temporary Files**: Automatic cleanup of temporary files

## Troubleshooting

### Common Issues

1. **"Module not found" errors**
   - The application tries to install missing packages automatically
   - For packages not in the common list, you may need to install them manually

2. **Execution timeouts**
   - Increase the timeout limit in the executor configuration
   - Optimize your notebook code for better performance

3. **Memory errors**
   - Increase the memory limit in the configuration
   - Consider using smaller datasets for web execution

4. **Upload errors**
   - Check file size (must be under 16MB)
   - Ensure file is a valid `.ipynb` format
   - Verify the JSON structure is valid

### Debug Mode

To run in debug mode for development:

```python
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
```

## Production Deployment

### Using Gunicorn

1. **Install Gunicorn**
   ```bash
   pip install gunicorn
   ```

2. **Run with Gunicorn**
   ```bash
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

### Environment Variables

```bash
export FLASK_ENV=production
export FLASK_SECRET_KEY=your-secret-key-here
```

### Nginx Configuration

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    client_max_body_size 20M;
}
```

## Docker Deployment

Create a `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

Build and run:
```bash
docker build -t jupyter-webapp .
docker run -p 5000:5000 jupyter-webapp
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review closed issues on GitHub
3. Create a new issue with detailed information

## Changelog

### Version 1.0.1
- **FIXED**: Removed signal-based timeout that caused "signal only works in main thread" error
- **IMPROVED**: Replaced timeout-decorator with thread-safe timeout mechanism
- **ENHANCED**: Better error handling and cleanup for notebook execution

### Version 1.0.0
- Initial release
- File upload and JSON paste functionality
- Safe notebook execution with timeouts
- Automatic package installation
- Responsive web interface
- Full notebook output display
