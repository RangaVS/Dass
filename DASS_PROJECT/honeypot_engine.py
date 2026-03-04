import socket
import threading
import time
from state_manager import dass_state

class ReconnaissanceDetector:
    def __init__(self):
        self.tripwire_ports = [
            21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 443, 445, 
            993, 995, 1433, 1521, 3306, 3389, 5432, 5900, 8080, 8443
        ]
        self.running = True

    def start(self):
        for port in self.tripwire_ports:
            threading.Thread(target=self._monitor_tripwire, args=(port,), daemon=True).start()

    def _monitor_tripwire(self, port):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('0.0.0.0', port))
            sock.listen(5)
            while self.running:
                try:
                    conn, addr = sock.accept()
                    attacker_ip = addr[0]
                    
                    service_name = "Unknown Service"
                    if port in [80, 443, 8080, 8443]: service_name = "Web/HTTP Service"
                    elif port in [22, 23, 3389, 5900]: service_name = "Remote Access (SSH/RDP)"
                    elif port in [3306, 1433, 5432, 1521]: service_name = "Database Server"
                    elif port in [135, 139, 445]: service_name = "Windows File Share (SMB)"
                    elif port in [25, 110, 143, 993, 995]: service_name = "Email Server"
                    
                    target_node = f"Env Tripwire (Port {port})"
                    # Sending 50 points instantly triggers the 5-second emergency shift!
                    dass_state.update_state(
                        points=50, 
                        method=f"Recon Scan: {service_name}", 
                        target=target_node, 
                        attacker_ip=attacker_ip
                    )
                    
                    conn.close()
                except:
                    pass
        except Exception:
            pass

class HoneypotInstance:
    def __init__(self, port, banner):
        self.port = port
        self.banner = banner
        self.running = True
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.settimeout(2.0) 

    def start(self):
        try:
            self.sock.bind(('0.0.0.0', self.port))
            self.sock.listen(15)
            threading.Thread(target=self.accept_loop, daemon=True).start()
        except Exception:
            self.running = False

    def accept_loop(self):
        while self.running:
            try:
                conn, addr = self.sock.accept()
                threading.Thread(target=self.handle_attack, args=(conn, addr[0]), daemon=True).start()
            except socket.timeout:
                continue
            except Exception: 
                continue

    def handle_attack(self, conn, attacker_ip):
        try:
            conn.settimeout(3.0)
            data = conn.recv(2048).decode('utf-8', errors='ignore')
            
            if not data:
                conn.close()
                return
            
            pattern = "General Malicious Probe"
            points = 20
            
            data_upper = data.upper()
            
            if data_upper.startswith("OPTIONS") or data_upper.startswith("HEAD"):
                pattern = "Banner Identity Grabbing"
                points = 30
            elif "/API/" in data_upper or "POST " in data_upper:
                pattern = "API Endpoint Enumeration"
                points = 35
            elif "GET /" in data_upper and "HTTP" in data_upper:
                pattern = "Directory/Path Fuzzing"
                points = 25
            elif "SELECT" in data_upper or "UNION" in data_upper:
                pattern = "SQL Injection Payload"
                points = 45
            elif "<SCRIPT>" in data_upper:
                pattern = "Cross-Site Scripting (XSS)"
                points = 40

            target_node = f"Decoy Port {self.port}"
            dass_state.update_state(points, method=pattern, target=target_node, attacker_ip=attacker_ip)
            
            conn.send(b"HTTP/1.1 500 Internal Server Error\r\n")
            conn.send(b"Server: " + self.banner.encode() + b"\r\n")
            for _ in range(3): 
                if not self.running: break
                time.sleep(3)
                conn.send(b"X-DASS-TARPIT: 0\r\n")
                
            conn.send(b"Connection: close\r\n\r\n")
            conn.close() 
            
        except Exception:
            try: conn.close()
            except: pass

    def stop(self):
        self.running = False
        try:
            self.sock.close()
        except Exception:
            pass