#!/usr/bin/env bash
# wifi-provisioning.sh — Portal WiFi con hostapd + interfaz virtual uap0
# Para Raspberry Pi OS Bookworm (NetworkManager)
# La interfaz uap0 hace de AP independientemente de wlan0

set -e

AP_SSID="PiConfig"
AP_PASSWORD="raspberry"        # Dejar vacío "" para red abierta
AP_IP="192.168.4.1"
AP_INTERFACE="uap0"            # Interfaz virtual AP (no toca wlan0)
WIFI_INTERFACE="wlan0"         # Interfaz cliente WiFi
PORTAL_DIR="/opt/wifi-provisioning"
WAIT_FOR_NETWORK=15            # Segundos esperando conexión al arranque
LOG_TAG="wifi-provisioning"

log() { logger -t "$LOG_TAG" "$1"; echo "[$(date '+%H:%M:%S')] $1"; }

is_wifi_connected() {
    nmcli -t -f DEVICE,STATE dev | grep -q "^${WIFI_INTERFACE}:connected$"
}

create_virtual_interface() {
    log "Creando interfaz virtual $AP_INTERFACE..."
    # Borrar si ya existe
    iw dev "$AP_INTERFACE" del 2>/dev/null || true
    # Obtener MAC de wlan0 para crear uap0
    local mac
    mac=$(cat /sys/class/net/$WIFI_INTERFACE/address)
    iw dev "$WIFI_INTERFACE" interface add "$AP_INTERFACE" type __ap
    # Asignar MAC ligeramente distinta para evitar conflictos
    ip link set "$AP_INTERFACE" address "02${mac:2}"
    log "Interfaz $AP_INTERFACE creada"
}

configure_hostapd() {
    log "Configurando hostapd..."
    cat > /tmp/hostapd.conf << EOF
interface=${AP_INTERFACE}
driver=nl80211
ssid=${AP_SSID}
hw_mode=g
channel=6
wmm_enabled=0
macaddr_acl=0
auth_algs=1
ignore_broadcast_ssid=0
EOF

    if [ -n "$AP_PASSWORD" ]; then
        cat >> /tmp/hostapd.conf << EOF
wpa=2
wpa_passphrase=${AP_PASSWORD}
wpa_key_mgmt=WPA-PSK
wpa_pairwise=TKIP
rsn_pairwise=CCMP
EOF
    fi
    log "hostapd configurado"
}

configure_dnsmasq() {
    log "Configurando dnsmasq..."
    cat > /tmp/dnsmasq-ap.conf << EOF
# Solo escuchar en la interfaz AP
interface=${AP_INTERFACE}
bind-interfaces
# DHCP: dar IPs en el rango 192.168.4.10-50
dhcp-range=192.168.4.10,192.168.4.50,255.255.255.0,24h
dhcp-option=3,${AP_IP}
dhcp-option=6,${AP_IP}
# Portal cautivo: redirigir todo el DNS al portal
address=/#/${AP_IP}
# No leer resolv.conf del sistema
no-resolv
EOF
    log "dnsmasq configurado"
}

start_ap() {
    log "=== Levantando AP '$AP_SSID' ==="

    # 1. Decir a NetworkManager que ignore uap0
    cat > /etc/NetworkManager/conf.d/unmanaged-uap0.conf << EOF
[keyfile]
unmanaged-devices=interface-name:uap0
EOF
    systemctl reload NetworkManager
    sleep 1

    # 2. Crear interfaz virtual
    create_virtual_interface

    # 3. Asignar IP al AP
    ip addr add "${AP_IP}/24" dev "$AP_INTERFACE"
    ip link set "$AP_INTERFACE" up

    # 4. Configurar y lanzar hostapd
    configure_hostapd
    hostapd /tmp/hostapd.conf &
    HOSTAPD_PID=$!
    sleep 2

    # 5. Configurar y lanzar dnsmasq
    configure_dnsmasq
    # Matar dnsmasq previo si existe
    pkill dnsmasq 2>/dev/null || true
    sleep 1
    dnsmasq -C /tmp/dnsmasq-ap.conf
    log "dnsmasq iniciado"

    # 6. Habilitar IP forwarding y redirigir HTTP al portal
    echo 1 > /proc/sys/net/ipv4/ip_forward
    iptables -t nat -A PREROUTING -i "$AP_INTERFACE" -p tcp --dport 80 \
        -j DNAT --to-destination "${AP_IP}:80" 2>/dev/null || true

    log "AP '$AP_SSID' activo — portal en http://${AP_IP}"

    # 7. Lanzar portal Flask (bloquea hasta que se conecte o falle)
    cd "$PORTAL_DIR"
    python3 portal.py

    # 8. Si Flask termina, limpiar
    stop_ap
}

stop_ap() {
    log "Deteniendo AP..."
    pkill hostapd  2>/dev/null || true
    pkill dnsmasq  2>/dev/null || true
    iptables -t nat -F PREROUTING 2>/dev/null || true
    iw dev "$AP_INTERFACE" del 2>/dev/null || true
    rm -f /etc/NetworkManager/conf.d/unmanaged-uap0.conf
    systemctl reload NetworkManager 2>/dev/null || true
    log "AP detenido"
}

main() {
    log "=== Iniciando wifi-provisioning ==="
    log "Esperando ${WAIT_FOR_NETWORK}s para conexión automática..."
    sleep "$WAIT_FOR_NETWORK"

    if is_wifi_connected; then
        log "wlan0 ya conectada. Portal no necesario."
        exit 0
    fi

    log "Sin conexión WiFi. Iniciando portal..."
    start_ap
}

# Limpiar al recibir señal de parada
trap stop_ap EXIT INT TERM

main
