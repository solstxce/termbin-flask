#!/usr/bin/env python3
"""
TCP to HTTP proxy for pastebin
Listens on port 9999 (like netcat) and proxies to HTTP /upload endpoint
"""

import socket
import threading
import subprocess
import sys

DOMAIN = "https://fc.thekvhkc.xyz"
HTTP_ENDPOINT = f"{DOMAIN}/upload"
LISTEN_PORT = 9999
LISTEN_ADDR = "0.0.0.0"

def handle_tcp_client(client_socket, address):
    """Handle TCP connection and proxy to HTTP."""
    try:
        # Receive all data from client
        data = b""
        while True:
            chunk = client_socket.recv(4096)
            if not chunk:
                break
            data += chunk
        
        if not data:
            client_socket.close()
            return
        
        # Send to HTTP endpoint via curl
        try:
            result = subprocess.run(
                ["curl", "-s", "-X", "POST", "--data-binary", "@-", HTTP_ENDPOINT],
                input=data,
                capture_output=True,
                timeout=10
            )
            
            # Send response back to client
            if result.stdout:
                client_socket.sendall(result.stdout)
            else:
                client_socket.sendall(b"Error: No response from server\n")
                
        except subprocess.TimeoutExpired:
            client_socket.sendall(b"Error: Request timeout\n")
        except Exception as e:
            client_socket.sendall(f"Error: {e}\n".encode())
            
    except Exception as e:
        print(f"[ERROR] Error handling client: {e}")
    finally:
        client_socket.close()

def start_tcp_proxy():
    """Start TCP proxy server."""
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind((LISTEN_ADDR, LISTEN_PORT))
        server_socket.listen(128)
        
        print(f"[STATUS] TCP Proxy listening on {LISTEN_ADDR}:{LISTEN_PORT}")
        print(f"[STATUS] Proxying to: {HTTP_ENDPOINT}")
        print("=" * 60)
        
        while True:
            client_socket, address = server_socket.accept()
            client_socket.settimeout(10)
            
            thread = threading.Thread(
                target=handle_tcp_client,
                args=(client_socket, address)
            )
            thread.daemon = True
            thread.start()
            
    except Exception as e:
        print(f"[ERROR] Server error: {e}")
    finally:
        server_socket.close()

if __name__ == "__main__":
    start_tcp_proxy()
