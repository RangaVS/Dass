import sqlite3
import time

def init_db():
    conn = sqlite3.connect('dass_forensics.db')
    cursor = conn.cursor()
    # Stores attacker patterns: IP, Port hit, and what they tried to do [cite: 112, 128]
    cursor.execute('''CREATE TABLE IF NOT EXISTS attack_logs 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT,
                       timestamp TEXT,
                       attacker_ip TEXT,
                       target_port INTEGER,
                       action_taken TEXT,
                       threat_level TEXT)''')
    conn.commit()
    conn.close()

def log_attack(ip, port, action, level):
    conn = sqlite3.connect('dass_forensics.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO attack_logs (timestamp, attacker_ip, target_port, action_taken, threat_level) VALUES (?, ?, ?, ?, ?)",
                   (time.strftime("%Y-%m-%d %H:%M:%S"), ip, port, action, level))
    conn.commit()
    conn.close()

init_db()