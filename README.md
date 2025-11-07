# Fiche Pastebin - Flask Version

A Flask-based pastebin server that replicates the functionality of the original C implementation with never-expiring files.

## Features

- ✅ Never-expiring files (no automatic cleanup)
- ✅ HTTP POST endpoint for uploading
- ✅ Instant URL generation
- ✅ Simple command-line interface
- ✅ Optional TCP proxy for netcat compatibility
- ✅ Logging support
- ✅ Works with Caddy reverse proxy

## Installation

### Requirements

- Python 3.6+
- Flask
- Caddy (optional, for reverse proxy)

### Install dependencies

```bash
pip install flask
```

## Usage

### Basic Setup

Start the Flask server:

```bash
python3 server.py -d https://fc.thekvhkc.xyz -w 5002 -o pastes -l fiche.log
```

**Options:**
- `-d, --domain`: Domain name for generated URLs (default: example.com)
- `-L, --listen-addr`: Listen address (default: 0.0.0.0)
- `-p, --port`: TCP port for netcat (default: 9999, disabled in Flask version)
- `-w, --web-port`: HTTP port for Flask server (default: 5000)
- `-s, --slug-len`: Slug length for paste names (default: 4)
- `-o, --output-dir`: Output directory for storing pastes (default: code)
- `-B, --buffer-size`: Buffer size in bytes (default: 32768)
- `-l, --log-file`: Path to log file (optional)

### Uploading Pastes

#### Using curl (HTTP POST)

```bash
echo "Hello, world!" | curl -X POST --data-binary @- https://fc.thekvhkc.xyz/upload
```

#### Using netcat (requires TCP proxy)

Start the TCP proxy in a separate terminal:

```bash
chmod +x nc-proxy.py
python3 nc-proxy.py
```

Then use netcat:

```bash
echo "Hello, world!" | nc localhost 9999
# or from another system:
echo "Hello, world!" | nc fc.thekvhkc.xyz 9999
```

#### Using the pb script

```bash
chmod +x pb
echo "Hello, world!" | ./pb
```

### Viewing Pastes

Pastes are accessible via HTTP:

```
https://fc.thekvhkc.xyz/abc123/
```

## Caddy Configuration

### Example Caddyfile

```caddy
fc.thekvhkc.xyz {
    # Pastebin HTTP endpoint
    handle {
        reverse_proxy 127.0.0.1:5002
    }
}

www.thekvhkc.xyz, thekvhkc.xyz {
    # Portfolio or other content
    reverse_proxy 127.0.0.1:3000
}
```

Reload Caddy after making changes:

```bash
caddy reload
```

## System Architecture

### Components

1. **Flask Web Server** (port 5002)
   - Handles HTTP requests
   - Serves `/upload` endpoint for POST requests
   - Serves paste files via `/<slug>/` routes

2. **TCP Proxy** (port 9999, optional)
   - Listens for netcat connections
   - Proxies TCP traffic to Flask `/upload` endpoint
   - Provides netcat-like interface

3. **Caddy Reverse Proxy** (port 443)
   - Handles HTTPS/SSL
   - Routes requests to Flask server
   - Manages certificates automatically

## File Structure

```
pastes/
├── abc123/
│   └── index.txt
├── def456/
│   └── index.txt
└── ...

fiche.log          # Connection log (if enabled)
```

## Logging

Enable logging with the `-l` option:

```bash
python3 server.py -d https://fc.thekvhkc.xyz -w 5002 -l fiche.log
```

Log format:

```
slug -- timestamp -- ip (hostname)
abc123 -- Mon Nov 7 15:30:45 2025 -- 192.168.1.1 (example.com)
```

## Running as a Service

### Systemd Service (Linux)

Create `/etc/systemd/system/fiche.service`:

```ini
[Unit]
Description=Fiche Pastebin Server
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/home/amadeus/Projects/fiche
ExecStart=/usr/bin/python3 /home/amadeus/Projects/fiche/server.py -d https://fc.thekvhkc.xyz -w 5002 -o /var/lib/fiche/pastes -l /var/log/fiche.log
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable fiche
sudo systemctl start fiche
sudo systemctl status fiche
```

### With TCP Proxy

Create `/etc/systemd/system/fiche-nc-proxy.service`:

```ini
[Unit]
Description=Fiche TCP to HTTP Proxy
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/home/amadeus/Projects/fiche
ExecStart=/usr/bin/python3 /home/amadeus/Projects/fiche/nc-proxy.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

## Troubleshooting

### Port 9999 Not Accessible

The TCP netcat port may be blocked by:

1. **Firewall Rules** - Check UFW or iptables
2. **Cloud Provider** - Check Azure NSG, AWS Security Groups, etc.
3. **TCP Proxy Not Running** - Ensure `nc-proxy.py` is running

Solution: Use HTTP POST with curl instead:

```bash
echo "test" | curl -X POST --data-binary @- https://fc.thekvhkc.xyz/upload
```

### HTTPS URL Issues

Ensure `-d` includes the full URL:

```bash
python3 server.py -d https://fc.thekvhkc.xyz
```

### Permissions Error

Ensure the output directory is writable:

```bash
chmod 755 pastes/
```

## Comparison with Original Fiche

| Feature | Original (C) | Flask Version |
|---------|--------------|---------------|
| Never-expiring files | ✅ | ✅ |
| Netcat interface | ✅ | ✅ (via proxy) |
| HTTP web interface | ❌ | ✅ |
| Caddy compatible | ✅ | ✅ |
| Logging | ✅ | ✅ |
| Custom domain | ✅ | ✅ |
| Slug length | ✅ | ✅ |

## License

MIT - See LICENSE file for details

## References

- Original Fiche: https://github.com/solusipse/fiche