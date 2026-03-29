'''WSGI entry point for Hostinger deployment'''
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project to path
sys.path.insert(0, os.path.dirname(__file__))

# Import Flask app
from backend.app import create_app

# Create app
result = create_app()

# Handle both app and socketio
if isinstance(result, tuple):
    app, socketio = result
else:
    app = result

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
