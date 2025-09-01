#!/usr/bin/env python3
"""
Simple Web Server for ITMS Web Interface
This script serves the HTML/CSS/JS files for the ITMS system.
"""

import http.server
import socketserver
import os
import sys
from pathlib import Path

class ITMSHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Add CORS headers for web interface
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()
    
    def do_OPTIONS(self):
        # Handle preflight requests
        self.send_response(200)
        self.end_headers()

def main():
    # Get the directory containing this script
    script_dir = Path(__file__).parent.absolute()
    web_interface_dir = script_dir / "web_interface"
    
    # Check if web_interface directory exists
    if not web_interface_dir.exists():
        print(f"❌ Error: web_interface directory not found at {web_interface_dir}")
        print("Please make sure the web_interface folder exists with index.html, styles.css, and script.js")
        sys.exit(1)
    
    # Change to the web_interface directory
    os.chdir(web_interface_dir)
    
    # Set up the server
    PORT = 8080
    Handler = ITMSHTTPRequestHandler
    
    try:
        with socketserver.TCPServer(("", PORT), Handler) as httpd:
            print("🚂 ITMS Web Interface Server")
            print("=" * 50)
            print(f"📁 Serving from: {web_interface_dir}")
            print(f"🌐 Web Interface: http://localhost:{PORT}")
            print(f"📄 Main Page: http://localhost:{PORT}/index.html")
            print("=" * 50)
            print("Press Ctrl+C to stop the server")
            print()
            
            # Check if index.html exists
            if not Path("index.html").exists():
                print("❌ Warning: index.html not found in web_interface directory")
                print("The web interface may not work properly.")
                print()
            
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"❌ Error: Port {PORT} is already in use")
            print("Try using a different port or stop the existing server")
        else:
            print(f"❌ Error starting server: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    main()










