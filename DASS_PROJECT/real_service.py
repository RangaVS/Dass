import threading
from flask import Flask, jsonify
import werkzeug.serving

def create_real_app():
    app = Flask(__name__)

    @app.route('/api/data')
    def get_data():
        # This is the secret data only accessible on the ACTIVE real port [cite: 10, 155]
        return jsonify({
            "status": "SUCCESS",
            "message": "Authorized access to secure data.",
            "secret_key": "DASS-GEMINI-2026-PRO"
        })

    @app.route('/')
    def heart_beat():
        return "Real Service Active"

    return app

class RealServiceThread(threading.Thread):
    def __init__(self, port):
        threading.Thread.__init__(self)
        self.port = port
        self.srv = None
        self.app = create_real_app()

    def run(self):
        # Using Werkzeug to handle the server in a thread-safe way for Windows 
        self.srv = werkzeug.serving.make_server('127.0.0.1', self.port, self.app)
        self.srv.serve_forever()

    def shutdown(self):
        if self.srv:
            self.srv.shutdown()