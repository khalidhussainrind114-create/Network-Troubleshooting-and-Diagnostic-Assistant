import platform
import re
import socket
import subprocess
import time
import urllib.request
from app.models import DiagnosticResult
from app.utils import validate_target, classify_command_status

def _run(args, timeout=20):
    start = time.perf_counter()
    try:
        p = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout, shell=False)
        out = (p.stdout or "") + (p.stderr or "")
        return p.returncode, out.strip(), (time.perf_counter()-start)*1000
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or "") + (e.stderr or "")
        if isinstance(out, bytes): out = out.decode(errors="replace")
        return 124, (str(out) + "\nCommand timed out.").strip(), (time.perf_counter()-start)*1000
    except OSError as e:
        return 125, str(e), (time.perf_counter()-start)*1000

def network_info():
    if platform.system() == "Windows":
        rc, out, ms = _run(["ipconfig", "/all"])
    else:
        rc, out, ms = _run(["ip", "addr"])
    return DiagnosticResult("Network Adapter Info", "INFO" if out else "ERROR",
        "Collected local network configuration." if out else "Could not collect network configuration.",
        platform.node(), out, ms)

def gateway_test():
    if platform.system() == "Windows":
        rc, out, _ = _run(["ipconfig"])
        match = re.search(r"Default Gateway[ .]*:\s*([0-9.]+)", out, re.I)
        gateway = match.group(1) if match else ""
    else:
        rc, out, _ = _run(["ip", "route", "show", "default"])
        match = re.search(r"default via ([0-9.]+)", out)
        gateway = match.group(1) if match else ""
    if not gateway:
        return DiagnosticResult("Gateway Test", "WARNING", "No IPv4 default gateway was detected.", details=out)
    cmd = ["ping", "-n", "2", gateway] if platform.system() == "Windows" else ["ping", "-c", "2", gateway]
    rc, output, ms = _run(cmd, 8)
    status = "PASS" if rc == 0 else "WARNING"
    return DiagnosticResult("Gateway Test", status, f"Default gateway {gateway}: {'reachable' if rc == 0 else 'no ping reply'}",
                            gateway, output, ms)

def ping_test(target):
    target = validate_target(target)
    cmd = ["ping", "-n", "4", target] if platform.system() == "Windows" else ["ping", "-c", "4", target]
    rc, out, ms = _run(cmd, 12)
    status = "PASS" if rc == 0 else ("WARNING" if "ttl=" in out.lower() or "bytes from" in out.lower() else "FAIL")
    loss = re.search(r"(\d+)%\s*loss", out, re.I)
    if status == "PASS" and loss and int(loss.group(1)) > 0:
        status = "WARNING"  # some packets were lost
    summary = "Ping replies received." if rc == 0 else "No successful ping response was detected."
    if loss: summary += f" Packet loss: {loss.group(1)}%."
    times = [float(x) for x in re.findall(r"time[=<]([\d.]+)\s*ms", out, re.I)]
    if times: summary += f" Average latency: {sum(times)/len(times):.1f} ms."
    return DiagnosticResult("Ping Test", status, summary, target, out, ms)

def dns_test(target):
    target = validate_target(target)
    query = target if not re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", target) else "example.com"
    start = time.perf_counter()
    try:
        infos = socket.getaddrinfo(query, None)
        addresses = sorted({x[4][0] for x in infos})
        ms = (time.perf_counter()-start)*1000
        return DiagnosticResult("DNS Test", "PASS", f"Resolved {query} to {', '.join(addresses)}", query,
                                "\n".join(addresses), ms)
    except socket.gaierror as e:
        ms = (time.perf_counter()-start)*1000
        return DiagnosticResult("DNS Test", "FAIL", f"DNS resolution failed for {query}.", query, str(e), ms)

def traceroute_test(target):
    target = validate_target(target)
    cmd = ["tracert", "-d", "-h", "12", "-w", "800", target] if platform.system() == "Windows" else ["traceroute", "-n", "-m", "12", "-w", "1", target]
    rc, out, ms = _run(cmd, 22)
    hops = re.findall(r"^\s*\d+\s+", out, re.M)
    status = "PASS" if rc == 0 and ("Trace complete" in out or "traceroute to" in out.lower()) else ("WARNING" if hops else "FAIL")
    return DiagnosticResult("Traceroute Test", status, f"Traceroute returned {len(hops)} hop line(s).", target, out, ms)

def port_test(target, ports=(53, 80, 443)):
    target = validate_target(target)
    rows, opened = [], []
    start = time.perf_counter()
    for port in ports:
        try:
            with socket.create_connection((target, port), timeout=2):
                rows.append(f"TCP {port}: OPEN")
                opened.append(port)
        except OSError as e:
            rows.append(f"TCP {port}: CLOSED/FILTERED ({e})")
    ms = (time.perf_counter()-start)*1000
    status = "PASS" if opened else "WARNING"
    return DiagnosticResult("TCP Port Check", status, f"{len(opened)} of {len(ports)} tested TCP ports accepted a connection.",
                            target, "\n".join(rows), ms)

def download_speed_test(url="https://speed.cloudflare.com/__down?bytes=5000000"):
    start = time.perf_counter()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "NetworkDiagnosticAssistant/1.0"})
        with urllib.request.urlopen(req, timeout=20) as response:
            data = response.read(5_000_000)
        elapsed = max(time.perf_counter()-start, 0.001)
        mbps = len(data)*8/elapsed/1_000_000
        return DiagnosticResult("Download Speed Test", "PASS", f"Measured download throughput: {mbps:.2f} Mbps",
                                url, f"Bytes received: {len(data)}\nElapsed: {elapsed:.2f} seconds\nDownload: {mbps:.2f} Mbps", elapsed*1000)
    except Exception as e:
        return DiagnosticResult("Download Speed Test", "ERROR", "Download speed test could not complete.", url, str(e),
                                (time.perf_counter()-start)*1000)

def public_ip():
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=5) as r:
            return r.read(100).decode().strip()
    except Exception:
        return "Unavailable (internet/API access required)"