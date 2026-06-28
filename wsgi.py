"""
WSGI entry point for Waitress Server
Run with: python wsgi.py
"""
from app import app, init_db
from waitress import serve

if __name__ == "__main__":
    with app.app_context():
        init_db()
    print("🚀 Starting Caffee Web Server...")
    print("📍 Server running on http://127.0.0.1:5000")
    print("📍 Server running on http://0.0.0.0:5000 (accessible from other devices)")
    print("Press Ctrl+C to stop the server")
    serve(app, host='0.0.0.0', port=5000, threads=4, connection_limit=200)

