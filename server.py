#!/usr/bin/env python3
"""
Flask-based pastebin server - equivalent to fiche with never-expiring files.

Usage:
    python server.py [options]

Example:
    cat file.txt | nc localhost 9999
"""

import os
import socket
import threading
import string
import random
import argparse
from datetime import datetime
from pathlib import Path
from flask import Flask, send_file, abort, request

# Configuration
class Config:
    def __init__(self):
        self.domain = "example.com"
        self.output_dir = "code"
        self.listen_addr = "0.0.0.0"
        self.port = 9999
        self.slug_len = 4
        self.https = False
        self.buffer_size = 32768
        self.log_file = None
        self.web_port = 5002

config = Config()

# Flask app for serving pastes
app = Flask(__name__)

# Symbol set for slug generation
SYMBOLS = string.ascii_lowercase + string.digits


def generate_slug(length=4):
    """Generate a random slug for the paste."""
    return ''.join(random.choice(SYMBOLS) for _ in range(length))


def create_paste_dir(slug):
    """Create directory for paste and return path."""
    paste_dir = Path(config.output_dir) / slug
    
    # Create output directory if it doesn't exist
    Path(config.output_dir).mkdir(parents=True, exist_ok=True)
    
    try:
        paste_dir.mkdir(parents=True, exist_ok=False)
        return paste_dir
    except FileExistsError:
        return None


def save_paste(data, slug):
    """Save paste data to file."""
    paste_dir = Path(config.output_dir) / slug
    file_path = paste_dir / "index.txt"
    
    with open(file_path, 'wb') as f:
        f.write(data)
    
    return file_path


def log_entry(ip, hostname, slug):
    """Log connection entry."""
    if not config.log_file:
        return
    
    timestamp = datetime.now().strftime("%a %b %d %H:%M:%S %Y")
    
    try:
        with open(config.log_file, 'a') as f:
            f.write(f"{slug} -- {timestamp} -- {ip} ({hostname})\n")
    except Exception as e:
        print(f"[ERROR] Could not write to log: {e}")


def handle_client(client_socket, address):
    """Handle incoming TCP connection."""
    ip = address[0]
    
    # Try to resolve hostname
    try:
        hostname = socket.gethostbyaddr(ip)[0]
    except:
        hostname = "n/a"
    
    timestamp = datetime.now().strftime("%a %b %d %H:%M:%S %Y")
    print(f"[STATUS] {timestamp}")
    print(f"[STATUS] Incoming connection from: {ip} ({hostname}).")
    
    try:
        # Receive data
        data = client_socket.recv(config.buffer_size)
        
        if not data or len(data) == 0:
            print(f"[ERROR] No data received from {ip}")
            client_socket.close()
            return
        
        # Generate unique slug
        slug = None
        attempts = 0
        max_attempts = 100
        
        while attempts < max_attempts:
            extra_len = attempts // 10  # Add extra character every 10 attempts
            temp_slug = generate_slug(config.slug_len + extra_len)
            
            if create_paste_dir(temp_slug):
                slug = temp_slug
                break
            
            attempts += 1
        
        if not slug:
            print(f"[ERROR] Could not generate unique slug after {max_attempts} attempts")
            client_socket.close()
            return
        
        # Save paste
        try:
            save_paste(data, slug)
        except Exception as e:
            print(f"[ERROR] Could not save paste: {e}")
            client_socket.close()
            return
        
        # Generate URL
        protocol = "https" if config.https else "http"
        url = f"{protocol}://{config.domain}/{slug}/\n"
        
        # Send response to client
        client_socket.sendall(url.encode())
        
        print(f"[STATUS] Received {len(data)} bytes, saved to: {slug}.")
        print("=" * 60)
        
        # Log the entry
        log_entry(ip, hostname, slug)
        
    except Exception as e:
        print(f"[ERROR] Error handling connection from {ip}: {e}")
    
    finally:
        client_socket.close()


def tcp_server():
    """TCP server disabled - use HTTP POST endpoint instead."""
    print(f"[STATUS] Starting fiche on {datetime.now().strftime('%a %b %d %H:%M:%S %Y')}...")
    print(f"[STATUS] Domain set to: {config.domain}.")
    print(f"[STATUS] TCP server disabled (use HTTP POST to /upload instead).")
    print("=" * 60)


@app.route('/<slug>/')
@app.route('/<slug>/<path:filename>')
def serve_paste(slug, filename='index.txt'):
    """Serve paste files via HTTP."""
    paste_path = Path(config.output_dir) / slug / filename
    
    if not paste_path.exists():
        abort(404)
    
    return send_file(paste_path, mimetype='text/plain')


@app.route('/upload', methods=['POST'])
def upload_paste():
    """HTTP endpoint for uploading pastes via POST."""
    
    data = request.get_data()
    
    if not data or len(data) == 0:
        return "No data received\n", 400
    
    # Generate unique slug
    slug = None
    attempts = 0
    max_attempts = 100
    
    while attempts < max_attempts:
        extra_len = attempts // 10
        temp_slug = generate_slug(config.slug_len + extra_len)
        
        if create_paste_dir(temp_slug):
            slug = temp_slug
            break
        
        attempts += 1
    
    if not slug:
        return "Could not generate unique slug\n", 500
    
    # Save paste
    try:
        save_paste(data, slug)
    except Exception as e:
        return f"Could not save paste: {e}\n", 500
    
    # Generate URL
    url = f"{config.domain}/{slug}/\n"
    
    # Log the entry
    log_entry(request.remote_addr, request.remote_addr, slug)
    
    return url, 200


@app.route('/')
def index():
    """Simple landing page."""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>Fiche Pastebin</title>
    <style>
        body {
            font-family: monospace;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
        }
        code {
            background: #f4f4f4;
            padding: 2px 6px;
            border-radius: 3px;
        }
        pre {
            background: #f4f4f4;
            padding: 15px;
            border-radius: 5px;
            overflow-x: auto;
        }
    </style>
</head>
<body>
    <h1>Fiche Pastebin</h1>
    <p>Command line pastebin for sharing terminal output.</p>
    
    <h2>Usage</h2>
    <p>Pipe text to the server:</p>
    <pre>cat file.txt | nc """ + config.domain.replace('http://', '').replace('https://', '') + f""" {config.port}</pre>
    
    <p>Or use echo:</p>
    <pre>echo "Hello, world!" | nc """ + config.domain.replace('http://', '').replace('https://', '') + f""" {config.port}</pre>
    
    <h2>Features</h2>
    <ul>
        <li>Files never expire</li>
        <li>Simple netcat interface</li>
        <li>Instant URL generation</li>
    </ul>
</body>
</html>
"""


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Fiche pastebin server (Flask version)')
    parser.add_argument('-d', '--domain', default='example.com', help='Domain name')
    parser.add_argument('-L', '--listen-addr', default='0.0.0.0', help='Listen address')
    parser.add_argument('-p', '--port', type=int, default=9999, help='TCP port for receiving pastes')
    parser.add_argument('-s', '--slug-len', type=int, default=4, help='Slug length')
    parser.add_argument('-o', '--output-dir', default='code', help='Output directory')
    parser.add_argument('-B', '--buffer-size', type=int, default=32768, help='Buffer size')
    parser.add_argument('-l', '--log-file', help='Log file path')
    parser.add_argument('-S', '--https', action='store_true', help='Use HTTPS in URLs')
    parser.add_argument('-w', '--web-port', type=int, default=5000, help='HTTP port for serving pastes')
    
    args = parser.parse_args()
    
    # Update config
    config.domain = args.domain
    config.listen_addr = args.listen_addr
    config.port = args.port
    config.slug_len = args.slug_len
    config.output_dir = args.output_dir
    config.buffer_size = args.buffer_size
    config.log_file = args.log_file
    config.https = args.https
    config.web_port = args.web_port
    
    # Add protocol prefix to domain if not present
    if not config.domain.startswith('http://') and not config.domain.startswith('https://'):
        protocol = 'https' if config.https else 'http'
        config.domain = f"{protocol}://{config.domain}"
    
    # Start TCP server in background thread
    tcp_thread = threading.Thread(target=tcp_server)
    tcp_thread.daemon = True
    tcp_thread.start()
    
    # Start Flask web server
    print(f"[STATUS] Web server starting on port {config.web_port}...")
    app.run(host=config.listen_addr, port=config.web_port, threaded=True)


if __name__ == '__main__':
    main()
