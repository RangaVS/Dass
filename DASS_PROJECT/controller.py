import time
from state_manager import dass_state
from honeypot_engine import HoneypotInstance, ReconnaissanceDetector

class DASSController:
    def __init__(self):
        self.active_traps = {} 
        self.recon_shield = ReconnaissanceDetector()
        self.recon_shield.start()

    def run(self):
        while True:
            new_port, old_port, banner = dass_state.rotate_identity()
            
            if old_port and old_port not in self.active_traps:
                trap = HoneypotInstance(old_port, banner)
                trap.start()
                self.active_traps[old_port] = trap

            current_trap_ports = [t['port'] for t in dass_state.get_state()['trap_history']]
            ports_to_close = []
            
            for port, trap_instance in self.active_traps.items():
                if port not in current_trap_ports:
                    trap_instance.stop()
                    ports_to_close.append(port)
            
            for p in ports_to_close:
                del self.active_traps[p]

            interval = dass_state.get_state()["shift_interval"]
            dass_state.emergency_flag.clear()
            dass_state.emergency_flag.wait(timeout=interval)