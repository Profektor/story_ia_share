#!/usr/bin/env python3
"""
Portal de configuración WiFi para Raspberry Pi Zero 2W
Versión 2 — hostapd + uap0
"""

import subprocess
import time
import threading
import os
from flask import Flask, render_template, request, jsonify, redirect

app = Flask(__name__)

def run_cmd(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", 1

def scan_networks():
    """Escanea redes con nmcli en wlan0."""
    run_cmd("nmcli dev wifi rescan ifname wlan0 2>/dev/null")
    time.sleep(3)
    out, rc = run_cmd("nmcli -t -f SSID,SIGNAL,SECURITY dev wifi list ifname wlan0")
    if rc != 0 or not out:
        return []

    networks = []
    seen = set()
    for line in out.splitlines():
        parts = line.split(":")
        if len(parts) < 2:
            continue
        ssid = parts[0].strip()
        if not ssid or ssid in seen or ssid == "PiConfig":
            continue
        try:
            signal = int(parts[1].strip())
        except ValueError:
            signal = 0
        security = parts[2].strip() if len(parts) > 2 else ""
        seen.add(ssid)
        networks.append({
            "ssid": ssid,
            "signal": signal,
            "security": security,
            "open": security in ("", "--")
        })

    networks.sort(key=lambda x: x["signal"], reverse=True)
    return networks

def connect_network(ssid, password):
    """Conecta wlan0 a la red indicada via nmcli."""
    run_cmd(f'nmcli con delete "{ssid}" 2>/dev/null')
    if password:
        cmd = f'nmcli dev wifi connect "{ssid}" password "{password}" ifname wlan0'
    else:
        cmd = f'nmcli dev wifi connect "{ssid}" ifname wlan0'
    out, rc = run_cmd(cmd, timeout=30)
    return rc == 0, out

def is_connected():
    out, _ = run_cmd("nmcli -t -f DEVICE,STATE dev")
    return "wlan0:connected" in out

def do_connect(ssid, password):
    """Ejecutado en hilo separado: conecta y para Flask si tiene éxito."""
    time.sleep(1)
    success, msg = connect_network(ssid, password)
    if success:
        time.sleep(3)
        # Parar Flask — el script principal limpiará el AP
        os.kill(os.getpid(), 15)  # SIGTERM
    # Si falla, Flask sigue corriendo y el usuario puede reintentar

@app.route("/")
def index():
    networks = scan_networks()
    return render_template("index.html", networks=networks)

@app.route("/scan")
def scan():
    return jsonify(scan_networks())

@app.route("/connect", methods=["POST"])
def connect():
    ssid     = request.form.get("ssid", "").strip()
    password = request.form.get("password", "").strip()
    if not ssid:
        return jsonify({"error": "SSID requerido"}), 400
    t = threading.Thread(target=do_connect, args=(ssid, password))
    t.daemon = True
    t.start()
    return render_template("connecting.html", ssid=ssid)

@app.route("/status")
def status():
    return jsonify({"connected": is_connected()})

@app.route("/<path:path>")
def catch_all(path):
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80, debug=False)
