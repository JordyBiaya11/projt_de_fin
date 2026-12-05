import ipaddress
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor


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
            results.append({
                "ip": ip_str,
                "mac": arp_table.get(ip_str, "—"),
                "status": "online" if is_alive else "offline",
            })

    results.sort(key=lambda r: ipaddress.ip_address(r["ip"]))
    return results