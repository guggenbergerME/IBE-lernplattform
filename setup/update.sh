#!/bin/bash
set -e

# =============================================================================
# I.B.E. Innovative Bauelemente - IBE-lernplattform Update
# =============================================================================

# Farben
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Variablen
PROJEKT_NAME="IBE-lernplattform"
INSTALL_DIR="/opt/IBE-lernplattform"

# Funktionen
info()    { echo -e "${YELLOW}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[OK]${NC} $1"; }
error()   { echo -e "${RED}[FEHLER]${NC} $1"; exit 1; }

# Banner
echo -e "${BLUE}"
echo "============================================================"
echo "  I.B.E. Innovative Bauelemente"
echo "  ${PROJEKT_NAME} Update"
echo "============================================================"
echo -e "${NC}"

# Root-Check
if [ "$EUID" -ne 0 ]; then
    error "Dieses Script muss als root ausgefuehrt werden!"
fi

# Pruefen ob Installationsverzeichnis existiert
if [ ! -d "${INSTALL_DIR}" ]; then
    error "Installationsverzeichnis ${INSTALL_DIR} nicht gefunden! Bitte zuerst setup.sh ausfuehren."
fi

# =============================================================================
# 1. In Projektverzeichnis wechseln
# =============================================================================
info "Wechsle in ${INSTALL_DIR}..."
cd "${INSTALL_DIR}"
success "Verzeichnis gewechselt."

# =============================================================================
# 2. Neuesten Code holen
# =============================================================================
info "Neuester Code wird geholt (git pull)..."
git pull
success "Code aktualisiert."

# =============================================================================
# 3. Container stoppen
# =============================================================================
info "Docker Container werden gestoppt..."
docker compose down
success "Container gestoppt."

# =============================================================================
# 4. Container neu bauen und starten
# =============================================================================
info "Docker Container werden neu gebaut und gestartet..."
docker compose up -d --build
success "Container gestartet."

# =============================================================================
# Abschluss
# =============================================================================
echo ""
echo -e "${GREEN}============================================================${NC}"
echo -e "${GREEN}  Update erfolgreich abgeschlossen!${NC}"
echo -e "${GREEN}============================================================${NC}"
echo ""
echo -e "  Projekt:   ${BLUE}${PROJEKT_NAME}${NC}"
echo -e "  Zugriff:   ${BLUE}http://10.100.1.178${NC}"
echo -e "  Verzeichnis: ${BLUE}${INSTALL_DIR}${NC}"
echo ""
