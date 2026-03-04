import time
import random
import threading
import sqlite3
import os
from threading import Lock

class StateManager:
    def __init__(self):
        self.lock = Lock()
        self.db_path = "dass_enterprise.db"
        self._init_database()
        
        loaded_blacklist = self._load_blacklist()
        loaded_timeline = self._load_recent_telemetry()

        self.state = {
            "current_state": "NORMAL",
            "recon_score": 0,
            "real_port": 5000,
            "active_banner": "nginx/1.18.0",
            "active_api": "/api/v1/secure",
            "active_dir": "/app/data_01",
            "last_shift": time.time(),
            "shift_interval": 20, 
            "total_hits": 0,
            "timeline": loaded_timeline, 
            "blacklist": loaded_blacklist,
            "graph_history": [],
            "trap_history": [],
            "emergency_shift": False,
            "ip_tracker": {}
        }
        self.banners = ["Apache/2.4.41 (Ubuntu)", "nginx/1.18.0", "Microsoft-IIS/10.0", "OpenSSH_8.2p1"]
        self.emergency_flag = threading.Event() 
        self.on_update_callback = None
        
        threading.Thread(target=self._decay_loop, daemon=True).start()

    def set_callback(self, callback):
        self.on_update_callback = callback

    def _trigger_update(self):
        if self.on_update_callback:
            self.on_update_callback(self.get_state())

    def _init_database(self):
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS blacklist (ip TEXT PRIMARY KEY)''')
            c.execute('''CREATE TABLE IF NOT EXISTS telemetry (id INTEGER PRIMARY KEY AUTOINCREMENT, time TEXT, ip TEXT, method TEXT, target TEXT, action TEXT, type TEXT)''')
            conn.commit()
            conn.close()

    def _load_blacklist(self):
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            c = conn.cursor()
            c.execute('SELECT ip FROM blacklist')
            ips = [row[0] for row in c.fetchall()]
            conn.close()
            return ips

    def _load_recent_telemetry(self):
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            c = conn.cursor()
            c.execute('SELECT time, ip, method, target, action, type FROM telemetry ORDER BY id DESC LIMIT 20')
            events = [{"time": r[0], "ip": r[1], "method": r[2], "target": r[3], "action": r[4], "type": r[5]} for r in c.fetchall()]
            conn.close()
            return events

    def _save_to_blacklist(self, ip):
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            c = conn.cursor()
            c.execute('INSERT OR IGNORE INTO blacklist (ip) VALUES (?)', (ip,))
            conn.commit()
            conn.close()

    def _save_telemetry(self, event):
        with self.lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            c = conn.cursor()
            c.execute('INSERT INTO telemetry (time, ip, method, target, action, type) VALUES (?, ?, ?, ?, ?, ?)', 
                      (event['time'], event['ip'], event['method'], event['target'], event['action'], event['type']))
            conn.commit()
            conn.close()

    def manual_block_ip(self, ip):
        """The God Switch: Instantly blocks an IP via human override."""
        with self.lock:
            if ip not in self.state["blacklist"]:
                self.state["blacklist"].append(ip)
                self._save_to_blacklist(ip) 
                
                event = {
                    "time": time.strftime("%H:%M:%S"), 
                    "ip": ip, 
                    "method": "MANUAL OVERRIDE (ADMIN)", 
                    "target": "Global Grid", 
                    "action": "SHIELD BLOCK", 
                    "type": "critical"
                }
                self.state["timeline"].insert(0, event)
                self.state["timeline"] = self.state["timeline"][:20]
                
                self.state["current_state"] = "ATTACK"
                self.state["shift_interval"] = 5
                self.state["emergency_shift"] = True
                
        self._save_telemetry(event)
        self._trigger_update() 
        self.emergency_flag.set()

    def _decay_loop(self):
        while True:
            time.sleep(10) 
            changed = False
            with self.lock:
                if self.state["recon_score"] > 0:
                    self.state["recon_score"] = max(0, self.state["recon_score"] - 5)
                    if self.state["recon_score"] < 20:
                        self.state["current_state"] = "NORMAL"
                        self.state["shift_interval"] = 20
                    elif self.state["recon_score"] < 50:
                        self.state["current_state"] = "SUSPICIOUS"
                        self.state["shift_interval"] = 15
                    self.state["graph_history"].append({"t": time.strftime("%H:%M:%S"), "v": self.state["recon_score"]})
                    if len(self.state["graph_history"]) > 20: self.state["graph_history"].pop(0)
                    changed = True
            if changed:
                self._trigger_update() 

    def rotate_identity(self):
        with self.lock:
            old_identity = {"port": self.state["real_port"], "api": self.state["active_api"], "dir": self.state["active_dir"], "banner": self.state["active_banner"]}
            self.state["trap_history"].insert(0, old_identity)
            self.state["trap_history"] = self.state["trap_history"][:1]
            
            active_ports = [t['port'] for t in self.state["trap_history"]]
            new_port = random.randint(5001, 5100)
            while new_port in active_ports or new_port == self.state["real_port"]:
                new_port = random.randint(5001, 5100)

            self.state["real_port"] = new_port
            self.state["active_api"] = f"/api/v{random.randint(10, 99)}/secure"
            self.state["active_dir"] = f"/app/data_{random.randint(100, 999)}"
            self.state["active_banner"] = random.choice(self.banners)
            self.state["last_shift"] = time.time()
            self.state["emergency_shift"] = False
            
            port_to_return = self.state["real_port"]
            old_port_to_return = old_identity["port"]
            banner_to_return = self.state["active_banner"]

        self._trigger_update() 
        return port_to_return, old_port_to_return, banner_to_return

    def update_state(self, points, method, target, attacker_ip="UNKNOWN"):
        with self.lock:
            action = "DETECTED"
            severity = "warn"
            
            if attacker_ip != "UNKNOWN":
                strikes = self.state["ip_tracker"].get(attacker_ip, 0) + 1
                self.state["ip_tracker"][attacker_ip] = strikes
                if strikes >= 3 and attacker_ip not in self.state["blacklist"]:
                    self.state["blacklist"].append(attacker_ip)
                    self._save_to_blacklist(attacker_ip) 
                    points += 50 
                    method = "Multi-Vector Scan"
                    target = "Global Grid"
                    action = "SHIELD BLOCK"
                    severity = "critical"
                    self.state["current_state"] = "ATTACK"
                    self.state["emergency_shift"] = True
                    self.emergency_flag.set()
            
            if points > 0:
                self.state["recon_score"] = min(100, self.state["recon_score"] + points)
                self.state["total_hits"] += 1
                
                # THIS IS THE 5-SECOND TRIGGER!
                if points >= 30: 
                    self.state["current_state"] = "ATTACK"
                    self.state["shift_interval"] = 5 
                    self.state["emergency_shift"] = True
                    self.emergency_flag.set()
            
            self.state["graph_history"].append({"t": time.strftime("%H:%M:%S"), "v": self.state["recon_score"]})
            if len(self.state["graph_history"]) > 20: self.state["graph_history"].pop(0)
            
            event = {"time": time.strftime("%H:%M:%S"), "ip": attacker_ip, "method": method, "target": target, "action": action, "type": severity}
            self.state["timeline"].insert(0, event)
            self.state["timeline"] = self.state["timeline"][:20]
            
        self._save_telemetry(event)
        self._trigger_update() 

    def get_state(self):
        with self.lock: return self.state.copy()

dass_state = StateManager()