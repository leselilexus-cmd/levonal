from app import app
from waitress import serve

print("🚀 Server starting on http://127.0.0.1:5500")
serve(app, host='127.0.0.1', port=5500)