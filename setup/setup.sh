#!/bin/bash
set -e

# =============================================================================
# I.B.E. Innovative Bauelemente - IBE-lernplattform Setup
# =============================================================================

# Farben
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Variablen
PROJEKT_NAME="IBE-lernplattform"
REPO_URL="https://github.com/guggenbergerME/IBE-lernplattform.git"
INSTALL_DIR="/opt/IBE-lernplattform"
APP_PORT=80
CT_IP="10.100.1.178"
ADMIN_USER="admin"
ADMIN_EMAIL="admin@ibe-innovativ.de"

# Funktionen
info()    { echo -e "${YELLOW}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[OK]${NC} $1"; }
error()   { echo -e "${RED}[FEHLER]${NC} $1"; exit 1; }

# Banner
echo -e "${BLUE}"
echo "============================================================"
echo "  I.B.E. Innovative Bauelemente"
echo "  ${PROJEKT_NAME} Setup"
echo "============================================================"
echo -e "${NC}"

# Root-Check
if [ "$EUID" -ne 0 ]; then
    error "Dieses Script muss als root ausgefuehrt werden!"
fi

# =============================================================================
# 1. System aktualisieren
# =============================================================================
info "System wird aktualisiert..."
apt update && apt upgrade -y
success "System aktualisiert."

# =============================================================================
# 2. Grundpakete installieren
# =============================================================================
info "Grundpakete werden installiert..."
apt install -y git curl wget nano htop ufw ca-certificates gnupg
success "Grundpakete installiert."

# =============================================================================
# 3. Docker installieren (offizielle Repos)
# =============================================================================
info "Docker wird installiert..."

# Alte Docker-Pakete entfernen (falls vorhanden)
for pkg in docker.io docker-doc docker-compose podman-docker containerd runc; do
    apt remove -y $pkg 2>/dev/null || true
done

# Docker GPG Key hinzufuegen
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg --yes
chmod a+r /etc/apt/keyrings/docker.gpg

# Docker Repository hinzufuegen
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  tee /etc/apt/sources.list.d/docker.list > /dev/null

# Docker installieren
apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
success "Docker installiert."

# =============================================================================
# 4. Docker Compose pruefen
# =============================================================================
info "Docker Compose wird geprueft..."
if docker compose version > /dev/null 2>&1; then
    success "Docker Compose Plugin ist verfuegbar: $(docker compose version)"
else
    error "Docker Compose Plugin konnte nicht installiert werden!"
fi

# =============================================================================
# 5. UFW Firewall konfigurieren
# =============================================================================
info "Firewall wird konfiguriert..."
ufw allow ssh
ufw allow ${APP_PORT}/tcp
echo "y" | ufw enable
success "Firewall konfiguriert (SSH + Port ${APP_PORT})."

# =============================================================================
# 6. Projektverzeichnis anlegen und Repository klonen
# =============================================================================
info "Projekt wird eingerichtet..."

if [ -d "${INSTALL_DIR}" ]; then
    info "Verzeichnis ${INSTALL_DIR} existiert bereits. Git pull wird ausgefuehrt..."
    cd "${INSTALL_DIR}"
    git pull
else
    info "Repository wird geklont..."
    git clone "${REPO_URL}" "${INSTALL_DIR}"
fi

cd "${INSTALL_DIR}"
success "Projekt eingerichtet in ${INSTALL_DIR}."

# =============================================================================
# 7. .env Datei erstellen
# =============================================================================
info ".env Datei wird erstellt..."

SECRET_KEY=$(openssl rand -hex 32)

cat > "${INSTALL_DIR}/.env" <<EOF
# =============================================================================
# I.B.E. Innovative Bauelemente - ${PROJEKT_NAME}
# Konfigurationsdatei
# =============================================================================

# App
APP_NAME=${PROJEKT_NAME}
APP_PORT=${APP_PORT}
ADMIN_USER=${ADMIN_USER}
ADMIN_EMAIL=${ADMIN_EMAIL}
SECRET_KEY=${SECRET_KEY}

# SMTP (Ausgehende E-Mails)
SMTP_HOST=smtp.ibe-innovativ.info
SMTP_PORT=587
SMTP_USER=schulung@ibe-innovativ.info
SMTP_PASS=CHANGE_ME
SMTP_FROM=schulung@ibe-innovativ.info
SMTP_TLS=true

# IMAP (Eingehende E-Mails)
IMAP_HOST=imap.ibe-innovativ.info
IMAP_PORT=993
IMAP_USER=schulung@ibe-innovativ.info
IMAP_PASS=CHANGE_ME
IMAP_SSL=true

# Entwicklungsmodus
DEV_MODE=false
EOF

success ".env Datei erstellt."

# =============================================================================
# 8. Docker Container starten
# =============================================================================
info "Docker Container werden gebaut und gestartet..."
cd "${INSTALL_DIR}"
docker compose up -d --build
success "Docker Container gestartet."

# =============================================================================
# Abschluss
# =============================================================================
echo ""
echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}  Installation erfolgreich abgeschlossen!${NC}"
echo -e "${GREEN}============================================================${NC}"
echo ""
echo -e "  Projekt:   ${BLUE}${PROJEKT_NAME}${NC}"
echo -e "  Zugriff:   ${BLUE}http://${CT_IP}${NC}"
echo -e "  Verzeichnis: ${BLUE}${INSTALL_DIR}${NC}"
echo ""
echo -e "${YELLOW}  WICHTIG: Bitte die .env Datei anpassen:${NC}"
echo -e "  ${BLUE}nano ${INSTALL_DIR}/.env${NC}"
echo -e "  (SMTP_PASS und IMAP_PASS muessen gesetzt werden)"
echo ""
