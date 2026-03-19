import traceback
import sys

try:
    print("Attempting to import app...")
    from app import app
    print("✅ App imported successfully!")
    
    print("\nStarting server with error logging...")
    from waitress import serve
    serve(app, host='127.0.0.1', port=5500)
    
except Exception as e:
    print("\n❌ ERROR CAUGHT:")
    print("-" * 50)
    traceback.print_exc()
    print("-" * 50)
    input("\nPress Enter to exit...")