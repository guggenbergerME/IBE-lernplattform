# Proxmox Container Setup - IBE-lernplattform

## Container-Informationen

| Parameter       | Wert                          |
|-----------------|-------------------------------|
| CT-ID           | 178                           |
| Hostname        | IBE-lernplattform             |
| IP-Adresse      | 10.100.1.178                  |
| Port            | 80                            |
| Install-Dir     | /opt/IBE-lernplattform        |
| Repository      | guggenbergerME/IBE-lernplattform |

---

## 1. LXC Container erstellen

```bash
pct create 178 local:vztmpl/debian-12-standard_12.7-1_amd64.tar.zst \
  --hostname IBE-lernplattform \
  --storage local-lvm \
  --rootfs local-lvm:8 \
  --memory 1024 \
  --swap 512 \
  --cores 2 \
  --features nesting=1,keyctl=1 \
  --unprivileged 1 \
  --net0 name=eth0,bridge=vmbr0,ip=10.100.1.178/24,gw=10.100.1.1 \
  --onboot 1 \
  --nameserver 10.100.1.1
```

## 2. Container starten und einloggen

```bash
pct start 178
pct enter 178
```

## 3. Netzwerk-Konfiguration

Die Netzwerk-Konfiguration wird automatisch durch den `pct create` Befehl gesetzt.
Zur Kontrolle:

```bash
cat /etc/network/interfaces
```

Erwartete Konfiguration:

```
auto lo
iface lo inet loopback

auto eth0
iface eth0 inet static
    address 10.100.1.178/24
    gateway 10.100.1.1
```

Nameserver pruefen:

```bash
cat /etc/resolv.conf
# nameserver 10.100.1.1
```

## 4. System aktualisieren

```bash
apt update && apt upgrade -y
```

## 5. Docker Installation

```bash
# Abhaengigkeiten installieren
apt install -y ca-certificates curl gnupg lsb-release

# Docker GPG Key hinzufuegen
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc

# Docker Repository hinzufuegen
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  tee /etc/apt/sources.list.d/docker.list > /dev/null

# Docker installieren
apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

### LXC-Features pruefen

Damit Docker im LXC-Container funktioniert, muessen folgende Features aktiviert sein:

- `nesting=1` - Erlaubt verschachtelte Container
- `keyctl=1` - Erlaubt Kernel-Keyring-Zugriff

Diese wurden bereits beim `pct create` Befehl gesetzt. Zur Kontrolle auf dem Proxmox-Host:

```bash
pct config 178 | grep features
# features: keyctl=1,nesting=1
```

### Docker testen

```bash
docker run --rm hello-world
```

## 6. Docker Compose Installation

Docker Compose ist als Plugin bereits durch `docker-compose-plugin` installiert.

```bash
docker compose version
```

## 7. Projekt einrichten

```bash
# Installationsverzeichnis erstellen
mkdir -p /opt/IBE-lernplattform
cd /opt/IBE-lernplattform

# Git installieren und Repository klonen
apt install -y git
git clone https://github.com/guggenbergerME/IBE-lernplattform.git .
```

## 8. Anwendung starten

```bash
cd /opt/IBE-lernplattform
docker compose up -d
```

## 9. Firewall-Regeln

### Variante A: iptables im Container

```bash
apt install -y iptables

# Port 80 (HTTP) erlauben
iptables -A INPUT -p tcp --dport 80 -j ACCEPT

# Regeln persistent machen
apt install -y iptables-persistent
netfilter-persistent save
```

### Variante B: Proxmox Firewall (empfohlen)

Auf dem Proxmox-Host die Firewall-Regel fuer CT 178 erstellen:

```bash
# Datei: /etc/pve/firewall/178.fw
cat << 'EOF' > /etc/pve/firewall/178.fw
[OPTIONS]
enable: 1

[RULES]
IN ACCEPT -p tcp -dport 80 -log nolog
EOF
```

Oder ueber die Proxmox Web-UI:
1. Datacenter -> CT 178 -> Firewall -> Options -> Firewall aktivieren
2. Datacenter -> CT 178 -> Firewall -> Add Rule:
   - Direction: IN
   - Action: ACCEPT
   - Protocol: tcp
   - Dest. Port: 80

## 10. Zugriff testen

```bash
curl http://10.100.1.178:80
```

Die Anwendung ist erreichbar unter: **http://10.100.1.178**
