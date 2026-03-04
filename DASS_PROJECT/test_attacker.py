import requests
import time

def simulate_recon(port):
    print(f"[*] Probing port {port}...")
    try:
        # Simulate a scan
        requests.get(f"http://127.0.0.1:{port}/admin", timeout=1)
    except:
        pass

if __name__ == "__main__":
    print("🚀 Starting Attacker Simulation...")
    # This will trigger the DASS state from NORMAL -> SUSPICIOUS
    ports_to_scan = [5000, 80, 443, 8080]
    for p in ports_to_scan:
        simulate_recon(p)
        time.sleep(2)