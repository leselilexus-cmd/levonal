from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return "✅ SERVER IS WORKING!"

if __name__ == "__main__":
    print("=" * 50)
    print("Starting minimal test server...")
    print("Access at: http://127.0.0.1:5500")
    print("=" * 50)
    app.run(host='127.0.0.1', port=5500, debug=False, threaded=True)