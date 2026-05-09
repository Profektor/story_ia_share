#!/usr/bin/env bash
# install.sh — Instalador v2 (hostapd + uap0)
set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
ok()   { echo -e "${GREEN}✓${NC} $1"; }
warn() { echo -e "${YELLOW}⚠${NC}  $1"; }
err()  { echo -e "${RED}✗${NC} $1"; exit 1; }
step() { echo -e "\n${YELLOW}▶${NC} $1"; }

[ "$EUID" -ne 0 ] && err "Ejecuta como root: sudo bash install.sh"

INSTALL_DIR="/opt/wifi-provisioning"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

step "Instalando dependencias..."
apt-get update -qq
apt-get install -y hostapd dnsmasq python3-flask iptables iw
# Asegurarse de que hostapd y dnsmasq no arrancan solos
systemctl unmask hostapd 2>/dev/null || true
systemctl disable hostapd 2>/dev/null || true
systemctl disable dnsmasq 2>/dev/null || true
ok "Dependencias instaladas"

step "Copiando archivos..."
mkdir -p "$INSTALL_DIR/templates"
cp "$SCRIPT_DIR/portal.py"                      "$INSTALL_DIR/"
cp "$SCRIPT_DIR/wifi-provisioning.sh"           "$INSTALL_DIR/"
cp "$SCRIPT_DIR/templates/index.html"           "$INSTALL_DIR/templates/"
cp "$SCRIPT_DIR/templates/connecting.html"      "$INSTALL_DIR/templates/"
chmod +x "$INSTALL_DIR/wifi-provisioning.sh"
chmod +x "$INSTALL_DIR/portal.py"
ok "Archivos en $INSTALL_DIR"

step "Instalando servicio systemd..."
cp "$SCRIPT_DIR/wifi-provisioning.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable wifi-provisioning.service
ok "Servicio habilitado"

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  ✅  Instalación completada (v2 — hostapd)${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "  AP:         PiConfig  (pass: raspberry)"
echo "  Portal:     http://192.168.4.1"
echo ""
echo "  Probar ahora sin reiniciar:"
echo "  sudo systemctl start wifi-provisioning"
echo ""
echo "  Ver logs:"
echo "  journalctl -u wifi-provisioning -f"
echo ""
