from flask import Flask, render_template_string, jsonify, send_file
from flask_socketio import SocketIO
import threading
import json
import csv
import io
from state_manager import dass_state
from controller import DASSController

app = Flask(__name__)
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins="*")

ctrl = DASSController()
threading.Thread(target=ctrl.run, daemon=True).start()

def push_update_to_clients(state_data):
    socketio.emit('state_update', state_data)

dass_state.set_callback(push_update_to_clients)

@socketio.on('connect')
def handle_connect():
    socketio.emit('state_update', dass_state.get_state())

UI_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>DASS // NEURAL DEFENSE GRID</title>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Rajdhani:wght@500;700&family=Share+Tech+Mono&display=swap" rel="stylesheet">
    <style>
        :root { --cyan: #00f3ff; --neon-green: #39ff14; --neon-red: #ff003c; --bg-dark: #050a15; --glass-panel: rgba(10, 15, 30, 0.75); --glass-border: rgba(0, 243, 255, 0.2); }
        body { background: var(--bg-dark); background-image: radial-gradient(circle at 50% 0%, #0d1b2a 0%, var(--bg-dark) 80%); color: #e2e8f0; font-family: 'Rajdhani', sans-serif; margin: 0; padding: 10px; height: 100vh; overflow: hidden; display: flex; flex-direction: column; }
        .header { display: flex; justify-content: space-between; align-items: center; padding: 12px 25px; margin-bottom: 10px; background: var(--glass-panel); border-radius: 10px; border: 1px solid var(--glass-border); backdrop-filter: blur(10px); box-shadow: 0 4px 30px rgba(0, 243, 255, 0.1); flex-shrink: 0; z-index: 1000;}
        h2 { margin: 0; color: var(--cyan); letter-spacing: 3px; text-shadow: 0 0 10px rgba(0, 243, 255, 0.5); font-weight: 700; }
        .grid-container { display: grid; grid-template-columns: 380px 1fr 380px; flex-grow: 1; gap: 10px; min-height: 0; margin-bottom: 10px; overflow: hidden; }
        .panel { background: var(--glass-panel); border: 1px solid var(--glass-border); border-radius: 10px; padding: 15px; display: flex; flex-direction: column; overflow: hidden; backdrop-filter: blur(10px); box-shadow: inset 0 0 20px rgba(0,0,0,0.5); }
        .node-card { background: rgba(0,0,0,0.6); border-radius: 8px; padding: 12px; margin-bottom: 15px; border-left: 4px solid; position: relative;}
        .node-alive { border-color: var(--neon-green); box-shadow: 0 0 15px rgba(57, 255, 20, 0.1); }
        .node-trap { border-color: var(--neon-red); box-shadow: 0 0 15px rgba(255, 0, 60, 0.1); }
        .node-title { font-size: 0.9rem; font-weight: bold; letter-spacing: 2px; margin-bottom: 10px; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 5px; }
        .data-row { display: flex; justify-content: space-between; margin-bottom: 5px; font-family: 'Share Tech Mono', monospace; font-size: 0.85rem; }
        .data-label { color: #64748b; }
        .data-val { color: #f8fafc; font-weight: bold; }
        .val-port { font-size: 1.2rem; }
        .status-box { font-size: 1.4rem; font-weight: bold; text-align: center; padding: 10px; border-radius: 6px; margin-bottom: 12px; border: 1px solid var(--neon-green); color: var(--neon-green); text-shadow: 0 0 8px var(--neon-green); box-shadow: inset 0 0 15px rgba(57, 255, 20, 0.1); transition: all 0.3s ease; letter-spacing: 2px; }
        .state-ATTACK { border-color: var(--neon-red) !important; color: var(--neon-red) !important; text-shadow: 0 0 10px var(--neon-red) !important; background: rgba(255, 0, 60, 0.1); box-shadow: 0 0 20px rgba(255, 0, 60, 0.4), inset 0 0 15px rgba(255, 0, 60, 0.2); animation: pulse-red 1.5s infinite; }
        @keyframes pulse-red { 0% { box-shadow: 0 0 10px rgba(255,0,60,0.2); } 50% { box-shadow: 0 0 25px rgba(255,0,60,0.6); } 100% { box-shadow: 0 0 10px rgba(255,0,60,0.2); } }
        .scroll-area { flex-grow: 1; overflow-y: auto; padding-right: 8px; font-family: 'Share Tech Mono', monospace; font-size: 0.85rem; }
        .scroll-area::-webkit-scrollbar { width: 4px; }
        .scroll-area::-webkit-scrollbar-thumb { background: var(--cyan); border-radius: 2px; }
        .footer-panel { background: var(--glass-panel); border: 1px solid var(--glass-border); border-radius: 10px; height: 180px; padding: 15px; display: grid; grid-template-columns: 1fr 300px; flex-shrink: 0; }
        .btn-export { background: transparent; color: var(--cyan); border: 1px solid var(--cyan); padding: 8px 15px; border-radius: 6px; cursor: pointer; font-family: 'Rajdhani', sans-serif; font-weight: 700; letter-spacing: 1px; transition: all 0.3s; text-transform: uppercase; }
        .btn-export:hover { background: var(--cyan); color: #000; box-shadow: 0 0 15px var(--cyan); }
        .clock-display { color: var(--neon-green); font-family: 'Share Tech Mono', monospace; font-size: 1.2rem; margin-right: 20px; text-shadow: 0 0 8px var(--neon-green); }
        .shift-container { margin-top: 5px; background: rgba(0,0,0,0.5); padding: 8px; border-radius: 6px; border: 1px solid #334155; }
        .progress-bg { height: 6px; background: #1e293b; border-radius: 3px; margin-top: 6px; overflow: hidden; }
        .progress-bar { height: 100%; background: var(--cyan); width: 100%; box-shadow: 0 0 10px var(--cyan); }
        #map-container { height: 100%; width: 100%; border-radius: 6px; border: 1px solid #334155; position: relative; z-index: 1;}
        .leaflet-container { background: #050a15 !important; }
        .gps_ring { border: 3px solid var(--neon-red); border-radius: 50%; height: 30px; width: 30px; animation: pulsate 1s ease-out infinite; position: absolute; left: -15px; top: -15px; box-shadow: 0 0 15px var(--neon-red); }
        @keyframes pulsate { 0% {transform: scale(0.1, 0.1); opacity: 0.0;} 50% {opacity: 1.0;} 100% {transform: scale(1.2, 1.2); opacity: 0.0;} }
        .laser-beam { stroke-dasharray: 10; animation: dash 1s linear infinite; }
        @keyframes dash { to { stroke-dashoffset: -20; } }
        #threat-overlay { position: absolute; top: 10%; left: 50%; transform: translateX(-50%); background: rgba(255, 0, 60, 0.8); color: white; padding: 10px 20px; font-size: 1.5rem; font-weight: bold; border-radius: 5px; z-index: 9999; display: none; text-shadow: 0 0 10px black; box-shadow: 0 0 30px var(--neon-red); letter-spacing: 2px; }
        .threat-popup .leaflet-popup-content-wrapper { background: rgba(10, 15, 30, 0.9); color: var(--cyan); border: 1px solid var(--neon-red); font-family: 'Share Tech Mono'; box-shadow: 0 0 10px var(--neon-red); }
        .threat-popup .leaflet-popup-tip { background: rgba(10, 15, 30, 0.9); border: 1px solid var(--neon-red); }
    </style>
</head>
<body>
    <div class="header">
        <h2>DASS // NEURAL DEFENSE GRID</h2>
        <div style="display: flex; align-items: center;">
            <span id="live-clock" class="clock-display">00:00:00</span>
            <button class="btn-export" onclick="window.location.href='/export'">[ EXPORT FORENSICS ]</button>
        </div>
    </div>
    
    <div class="grid-container">
        <div class="panel">
            <h4 style="margin:0 0 10px 0; color:var(--cyan); letter-spacing:1px; border-bottom:1px solid #334155; padding-bottom:5px;">SURFACE GEOMETRY</h4>
            <div class="node-card node-alive">
                <div class="node-title" style="color:var(--neon-green);">[ ALIVE SERVICE NODE ]</div>
                <div class="data-row"><span class="data-label">NETWORK PORT:</span><span class="data-val val-port" style="color:var(--neon-green);" id="v-port">--</span></div>
                <div class="data-row"><span class="data-label">SECURE API:</span><span class="data-val" style="color:#e879f9;" id="v-api">--</span></div>
                <div class="data-row"><span class="data-label">DIRECTORY:</span><span class="data-val" style="color:var(--cyan);" id="v-dir">--</span></div>
                <div class="data-row"><span class="data-label">SERVER BANNER:</span><span class="data-val" id="v-banner">--</span></div>
            </div>
            <div class="node-card node-trap">
                <div class="node-title" style="color:var(--neon-red);">[ ACTIVE DECOY SENSOR ]</div>
                <div class="data-row"><span class="data-label">TRAP PORT:</span><span class="data-val val-port" style="color:var(--neon-red);" id="t-port">--</span></div>
                <div class="data-row"><span class="data-label">RETIRED API:</span><span class="data-val" style="color:#e879f9;" id="t-api">--</span></div>
                <div class="data-row"><span class="data-label">RETIRED DIR:</span><span class="data-val" style="color:var(--cyan);" id="t-dir">--</span></div>
                <div class="data-row"><span class="data-label">SPOOFED BANNER:</span><span class="data-val" id="t-banner">--</span></div>
            </div>
            <div class="shift-container">
                <span style="font-size:0.75rem; color:#64748b; font-weight:bold;">MUTATION IN: <span id="v-countdown-text" style="color:var(--cyan);">20.0s</span></span>
                <div class="progress-bg"><div id="shift-bar" class="progress-bar"></div></div>
            </div>
            <div style="margin-top:15px;">
                <span style="font-size:0.75rem; color:#64748b; font-weight:bold;">RECON INTENSITY THREAT LEVEL</span>
                <div class="progress-bg" style="height: 8px;">
                    <div id="recon-bar" style="height:100%; background:var(--neon-red); width:0%; transition:1s;"></div>
                </div>
            </div>
        </div>

        <div class="panel" style="padding: 10px; position: relative;">
            <h4 style="margin:0 0 10px 10px; color:var(--cyan); letter-spacing:1px; z-index: 10; position:absolute;">GLOBAL THREAT MATRIX</h4>
            <div id="threat-overlay">CRITICAL INTRUSION DETECTED</div>
            <div id="map-container"></div>
        </div>

        <div class="panel">
            <h4 style="margin:0 0 10px 0; color:var(--cyan); letter-spacing:1px; border-bottom:1px solid #334155; padding-bottom:10px;">TACTICAL OVERRIDE</h4>
            <div style="display:flex; gap: 8px; margin-bottom: 15px;">
                <input type="text" id="manual-ip-input" placeholder="ENTER IP TO PURGE..." style="flex-grow:1; background:rgba(0,0,0,0.6); border:1px solid var(--neon-red); color:var(--cyan); padding:8px; border-radius:4px; font-family:'Share Tech Mono'; outline:none;">
                <button onclick="executeManualBlock()" style="background:rgba(255,0,60,0.2); border:1px solid var(--neon-red); color:var(--neon-red); font-weight:bold; cursor:pointer; padding:8px 15px; border-radius:4px; transition:0.3s; font-family:'Rajdhani', sans-serif; letter-spacing:1px;">[ EXECUTE ]</button>
            </div>
            <h4 style="margin:0 0 10px 0; color:var(--cyan); letter-spacing:1px; border-bottom:1px solid #334155; padding-bottom:10px;">ESSENTIAL FORENSICS</h4>
            <div id="log-list" class="scroll-area"></div>
        </div>
    </div>

    <div class="footer-panel">
        <div style="position:relative; height:100%; width: 100%;"><canvas id="reconChart"></canvas></div>
        <div style="padding-left:20px; display:flex; flex-direction:column; justify-content:center; border-left: 1px solid var(--glass-border);">
            <p style="margin:5px 0; font-family:'Share Tech Mono'; color:#94a3b8; font-size:0.8rem;">TOTAL INTRUSIONS <br><span id="v-hits" style="color:var(--neon-red); font-size:1.8rem; text-shadow: 0 0 10px rgba(255,0,60,0.5);">0</span></p>
            <p style="margin:5px 0; font-family:'Share Tech Mono'; color:#94a3b8; font-size:0.8rem;">SHIELD BLOCKS (IPs) <br><span id="v-black" style="color:var(--cyan); font-size:1.8rem; text-shadow: 0 0 10px rgba(0,243,255,0.5);">0</span></p>
            <p style="margin:5px 0; font-family:'Share Tech Mono'; color:#94a3b8; font-size:0.8rem;">CURRENT STATE <br><span id="v-state-bottom" style="color:var(--neon-green); font-size:1.2rem; font-weight:bold;">NORMAL</span></p>
        </div>
    </div>

    <script>
        function executeManualBlock() {
            let ipToBlock = document.getElementById('manual-ip-input').value.trim();
            if(ipToBlock === "") return;
            fetch(`/api/block/${ipToBlock}`, { method: 'POST' })
                .then(response => response.json())
                .then(data => { document.getElementById('manual-ip-input').value = ""; })
                .catch(err => console.log(err));
        }

        var map = L.map('map-container', { zoomControl: false, worldCopyJump: false, maxBounds: [[-90, -180], [90, 180]], maxBoundsViscosity: 1.0 }).setView([20, 0], 2);
        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', { noWrap: true, bounds: [[-90, -180], [90, 180]] }).addTo(map);

        const homeBase = [20.5937, 78.9629]; 
        var pulseIcon = L.divIcon({ className: 'css-icon', html: '<div class="gps_ring"></div>', iconSize: [30,30] });
        let mappedIPs = new Set();

        function plotThreatOnMap(ip, method) {
            if (ip === "127.0.0.1" || ip === "localhost") {
                const demoIPs = ["103.82.14.5", "185.17.204.1", "45.227.255.1", "175.45.176.1"]; 
                ip = demoIPs[Math.floor(Math.random() * demoIPs.length)];
            }
            if (ip === "UNKNOWN" || mappedIPs.has(ip)) return;
            
            mappedIPs.add(ip);
            $('#threat-overlay').fadeIn(100).delay(2000).fadeOut(500);
            
            fetch(`http://ip-api.com/json/${ip}`)
                .then(response => response.json())
                .then(data => {
                    if (data.status === "success") {
                        var marker = L.marker([data.lat, data.lon], {icon: pulseIcon}).addTo(map);
                        marker.bindPopup(`<b>THREAT DETECTED</b><br>IP: ${ip}<br>Location: ${data.city}, ${data.country}<br>Method: ${method}`, {className: 'threat-popup'}).openPopup();
                        var laser = L.polyline([homeBase, [data.lat, data.lon]], { color: 'var(--neon-red)', weight: 2, dashArray: '10, 10', className: 'laser-beam' }).addTo(map);
                        map.flyTo([data.lat, data.lon], 4, {duration: 1.5});
                        setTimeout(() => { map.removeLayer(laser); }, 5000);
                    }
                }).catch(err => console.log(err));
        }

        setInterval(() => { $('#live-clock').text(new Date().toLocaleTimeString('en-US', { hour12: false })); }, 1000);

        let currentInterval = 20;
        let timeLeft = 20;
        let lastKnownShift = 0;
        
        setInterval(() => {
            timeLeft -= 0.1;
            if (timeLeft < 0) timeLeft = 0; 
            let percentage = (timeLeft / currentInterval) * 100;
            $('#shift-bar').css('width', percentage + '%');
            $('#v-countdown-text').text(Math.max(0, timeLeft).toFixed(1) + 's');
        }, 100);

        const ctx = document.getElementById('reconChart').getContext('2d');
        const reconChart = new Chart(ctx, { type: 'line', data: { labels: [], datasets: [{ data: [], borderColor: '#00f3ff', borderWidth: 2, tension: 0.3, fill: true, backgroundColor: 'rgba(0, 243, 255, 0.05)', pointBackgroundColor: '#39ff14', pointRadius: 2 }] }, options: { responsive:true, maintainAspectRatio:false, scales:{y:{min:0,max:100, display:true, grid:{color:'rgba(255,255,255,0.05)'}, ticks:{color:'#64748b'}}, x:{display:false}}, plugins:{legend:{display:false}}, animation: { duration: 0 } } });

        const socket = io();
        socket.on('state_update', function(data) {
            if (data.last_shift !== lastKnownShift) { lastKnownShift = data.last_shift; currentInterval = data.shift_interval; timeLeft = data.shift_interval; } 
            else if (data.shift_interval !== currentInterval) { currentInterval = data.shift_interval; if (timeLeft > currentInterval) timeLeft = currentInterval; }

            $('#v-state-bottom').text(data.current_state);
            if(data.current_state === 'ATTACK') { $('#v-state-bottom').css('color', 'var(--neon-red)'); }
            else { $('#v-state-bottom').css('color', 'var(--neon-green)'); }

            $('#v-port').text(data.real_port);
            $('#v-api').text(data.active_api);
            $('#v-dir').text(data.active_dir);
            $('#v-banner').text(data.active_banner);
            
            if(data.trap_history.length > 0) {
                let t = data.trap_history[0];
                $('#t-port').text(t.port);
                $('#t-api').text(t.api);
                $('#t-dir').text(t.dir);
                $('#t-banner').text(t.banner);
            }

            $('#recon-bar').css('width', data.recon_score + '%');
            $('#v-hits').text(data.total_hits);
            $('#v-black').text(data.blacklist.length);
            
            let lHtml = '';
            data.timeline.forEach((e, index) => {
                let alertColor = e.type === 'critical' ? 'var(--neon-red)' : '#fbbf24';
                let actionColor = e.action === 'SHIELD BLOCK' ? 'var(--neon-red)' : 'var(--neon-green)';
                lHtml += `<div style="margin-bottom:10px; border-bottom:1px solid rgba(255,255,255,0.05); padding-bottom:5px;">
                    <span style="color:#64748b">[${e.time}]</span><br>
                    <span style="color:#94a3b8;">SRC:</span> <span style="color:var(--cyan)">${e.ip}</span><br>
                    <span style="color:#94a3b8;">ATK:</span> <span style="color:${alertColor}">${e.method}</span>
                    <span style="float:right; color:${actionColor}; text-shadow:0 0 5px ${actionColor};">[${e.action}]</span>
                </div>`;
                if(index === 0 && e.action !== "NORMAL") { plotThreatOnMap(e.ip, e.method); }
            });
            $('#log-list').html(lHtml);
            reconChart.data.labels = data.graph_history.map(g => g.t);
            reconChart.data.datasets[0].data = data.graph_history.map(g => g.v);
            reconChart.update('none');
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index(): return render_template_string(UI_TEMPLATE)

@app.route('/export')
def export_data():
    state = dass_state.get_state()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Timestamp', 'Attacker IP', 'Attack Method', 'Target Vector', 'System Action'])
    for e in state['timeline']: writer.writerow([e['time'], e['ip'], e['method'], e['target'], e['action']])
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()), mimetype='text/csv', as_attachment=True, download_name='DASS_Forensic_Report.csv')

@app.route('/api/block/<ip>', methods=['POST'])
def manual_block(ip):
    dass_state.manual_block_ip(ip)
    return jsonify({"status": "success", "blocked_ip": ip})

if __name__ == '__main__':
    socketio.run(app, port=8000, debug=False)