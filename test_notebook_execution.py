#!/usr/bin/env python3

import json
import sys
import os
sys.path.append('.')

from utils.notebook_executor import NotebookExecutor

def test_notebook():
    """Test the notebook execution and identify the HTML conversion issue."""
    print("Starting notebook test...")
    
    # Test the notebook
    executor = NotebookExecutor()
    
    # Read test notebook
    try:
        with open('test_notebook.ipynb', 'r') as f:
            nb_content = f.read()
        print("✓ Notebook file read successfully")
    except Exception as e:
        print(f"✗ Error reading notebook: {e}")
        return
    
    # Test validation
    print("\n1. Testing notebook validation...")
    is_valid, nb_dict, error = executor.validate_notebook(nb_content)
    print(f"Valid: {is_valid}")
    if error:
        print(f"Validation Error: {error}")
        return
    else:
        print("✓ Notebook validation passed")
    
    # Test execution without package installation
    print("\n2. Testing notebook execution...")
    try:
        success, html, exec_error = executor.execute_notebook(nb_dict, install_missing_packages=False)
        print(f"Execution success: {success}")
        if exec_error:
            print(f"Execution error: {exec_error}")
        else:
            print(f"✓ Execution completed, HTML output length: {len(html) if html else 0}")
            
            # Save HTML output for inspection
            if html:
                with open('debug_output.html', 'w') as f:
                    f.write(html)
                print("✓ HTML output saved to debug_output.html")
    except Exception as e:
        print(f"✗ Exception during execution: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_notebook()
