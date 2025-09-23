"""
Minimal Flask app to test WebRTC audio functionality
"""

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'test-audio-key'
socketio = SocketIO(app, cors_allowed_origins="*")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/save_audio_config', methods=['POST'])
def save_audio_config():
    """Minimal audio config endpoint for testing"""
    data = request.get_json()
    return jsonify({
        'success': True,
        'message': 'Audio configuration saved successfully',
        'config': data
    })

@app.route('/api/test_audio_connection', methods=['POST'])
def test_audio_connection():
    """Minimal audio connection test endpoint"""
    return jsonify({
        'success': True,
        'message': 'Audio connection test successful'
    })

if __name__ == '__main__':
    print("Starting minimal audio test server...")
    print("Open http://localhost:5000 to test the audio interface")
    app.run(debug=True, host='0.0.0.0', port=5000)