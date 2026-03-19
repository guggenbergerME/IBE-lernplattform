# IBE-lernplattform - Installation

**Firma:** I.B.E. Innovative Bauelemente

---

## Voraussetzungen

- Debian 12 (Bookworm) LXC-Container oder VM
- Mindestens 2 GB RAM
- Mindestens 10 GB Speicherplatz
- Internetzugang (fuer Docker-Images und Git)
- Root-Zugriff

Docker und Docker Compose werden automatisch durch das Setup-Script installiert.

---

## Schnellinstallation

Einzeiler fuer die schnelle Installation auf einem frischen Debian 12 System:

```bash
apt update && apt install -y git && git clone https://github.com/guggenbergerME/IBE-lernplattform.git /opt/IBE-lernplattform && bash /opt/IBE-lernplattform/setup/setup.sh
```

---

## Manuelle Installation (Schritt fuer Schritt)

### 1. System aktualisieren

```bash
apt update && apt upgrade -y
```

### 2. Git installieren

```bash
apt install -y git
```

### 3. Repository klonen

```bash
git clone https://github.com/guggenbergerME/IBE-lernplattform.git /opt/IBE-lernplattform
```

### 4. Setup-Script ausfuehren

```bash
cd /opt/IBE-lernplattform
bash setup/setup.sh
```

Das Script erledigt folgende Schritte automatisch:

- System-Updates und Grundpakete
- Docker und Docker Compose Installation
- UFW Firewall Konfiguration (SSH + Port 80)
- `.env` Konfigurationsdatei erstellen
- Docker Container bauen und starten

### 5. Konfiguration anpassen

```bash
nano /opt/IBE-lernplattform/.env
```

Mindestens die SMTP/IMAP-Passwoerter muessen gesetzt werden (siehe Abschnitt Konfiguration).

---

## Update

### Automatisch

```bash
bash /opt/IBE-lernplattform/setup/update.sh
```

### Manuell

```bash
cd /opt/IBE-lernplattform
git pull
docker compose down
docker compose up -d --build
```

---

## Konfiguration

Die Konfiguration erfolgt ueber die Datei `/opt/IBE-lernplattform/.env`:

| Variable       | Beschreibung                          | Standardwert                  |
|----------------|---------------------------------------|-------------------------------|
| `APP_NAME`     | Name der Anwendung                    | `IBE-lernplattform`          |
| `APP_PORT`     | Port der Webanwendung                 | `80`                          |
| `ADMIN_USER`   | Administrator-Benutzername            | `admin`                       |
| `ADMIN_EMAIL`  | Administrator-E-Mail                  | `admin@ibe-innovativ.de`     |
| `SECRET_KEY`   | Geheimer Schluessel (automatisch generiert) | *(zufaellig)*            |
| `SMTP_HOST`    | SMTP-Server fuer ausgehende E-Mails  | `smtp.ibe-innovativ.info`    |
| `SMTP_PORT`    | SMTP-Port                             | `587`                         |
| `SMTP_USER`    | SMTP-Benutzername                     | `schulung@ibe-innovativ.info`|
| `SMTP_PASS`    | SMTP-Passwort                         | `CHANGE_ME`                   |
| `SMTP_FROM`    | Absender-Adresse                      | `schulung@ibe-innovativ.info`|
| `SMTP_TLS`     | TLS-Verschluesselung fuer SMTP       | `true`                        |
| `IMAP_HOST`    | IMAP-Server fuer eingehende E-Mails  | `imap.ibe-innovativ.info`    |
| `IMAP_PORT`    | IMAP-Port                             | `993`                         |
| `IMAP_USER`    | IMAP-Benutzername                     | `schulung@ibe-innovativ.info`|
| `IMAP_PASS`    | IMAP-Passwort                         | `CHANGE_ME`                   |
| `IMAP_SSL`     | SSL-Verschluesselung fuer IMAP       | `true`                        |
| `DEV_MODE`     | Entwicklungsmodus                     | `false`                       |

---

## Zugriff

Nach der Installation ist die Anwendung erreichbar unter:

```
http://10.100.1.178
```

---

## Troubleshooting

### Logs anzeigen

Alle Container-Logs:

```bash
cd /opt/IBE-lernplattform
docker compose logs
```

Logs eines bestimmten Services (live):

```bash
docker compose logs -f <service-name>
```

### Container-Status pruefen

```bash
docker compose ps
```

### Container neu starten

```bash
cd /opt/IBE-lernplattform
docker compose restart
```

### Komplett neu bauen

```bash
cd /opt/IBE-lernplattform
docker compose down
docker compose up -d --build
```

### Firewall-Status pruefen

```bash
ufw status
```

### Docker-Status pruefen

```bash
systemctl status docker
```

### Alle Docker-Ressourcen aufraeumen (Vorsicht!)

```bash
docker system prune -af
```

---

*I.B.E. Innovative Bauelemente*
