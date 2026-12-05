import ipaddress
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

# Base de données étendue des préfixes MAC (OUI)
OUI_DB = {
    "54:1F:8D": "PC",      # Ton appareil (probablement un PC/HP)
    "0A:B8:EC": "PC",      # Adresse locale
    "86:04:02": "Mobile",  # Adresse locale (souvent téléphone)
    "46:02:FB": "Mobile",  # Adresse locale (souvent téléphone)
    "00:1A:2B": "Routeur",
    "00:50:56": "Serveur", 
    "00:0C:29": "Serveur", 
    "00:1B:63": "PC",      
    "AC:DE:48": "PC",      
    "F0:18:98": "Mobile",  
    "00:26:BB": "Mobile",  
    "00:1E:C2": "PC",      
    "00:21:9B": "PC",      
    "00:1C:42": "PC",      
    "00:25:90": "Serveur", 
    "00:1A:A0": "PC",      
    "00:15:5D": "Serveur", 
    "00:16:3E": "Serveur", 
    "00:1C:B3": "Mobile",  
    "00:03:93": "PC",      
    "00:0D:93": "PC",      
    "00:23:12": "Mobile",  
    "00:1D:7E": "Routeur", # Cisco
    "00:1E:13": "Routeur", # Cisco
    "00:18:39": "Routeur", # Cisco
}

def guess_device_type(mac):
    if not mac or mac == "—":
        return "Inconnu"
    prefix = mac[:8].upper()
    return OUI_DB.get(prefix, "Inconnu")

def ping_host(ip, timeout_ms=500):
    try:
        result = subprocess.run(
            ["ping", "-n", "1", "-w", str(timeout_ms), str(ip)],
            capture_output=True,
            text=True,
            timeout=2,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False

def get_arp_table():
    try:
        result = subprocess.run(
            ["arp", "-a"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (subprocess.TimeoutExpired, OSError):
        return {}

    arp = {}
    pattern = re.compile(
        r"(\d{1,3}(?:\.\d{1,3}){3})\s+([0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})"
    )
    for line in result.stdout.splitlines():
        match = pattern.search(line)
        if match:
            ip, mac = match.groups()
            arp[ip] = mac.upper().replace("-", ":")
    return arp

def scan_network(cidr, max_workers=64):
    try:
        network = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        raise ValueError(f"Sous-reseau invalide : {cidr}")

    hosts = list(network.hosts())
    if len(hosts) > 1024:
        raise ValueError("Sous-reseau trop grand (max 1024 hotes)")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        alive = list(executor.map(ping_host, hosts))

    arp_table = get_arp_table()

    results = []
    for ip, is_alive in zip(hosts, alive):
        ip_str = str(ip)
        if is_alive or ip_str in arp_table:
            mac = arp_table.get(ip_str, "—")
            results.append({
                "ip": ip_str,
                "mac": mac,
                "status": "online" if is_alive else "offline",
                "type": guess_device_type(mac)
            })

    results.sort(key=lambda r: ipaddress.ip_address(r["ip"]))
    return results