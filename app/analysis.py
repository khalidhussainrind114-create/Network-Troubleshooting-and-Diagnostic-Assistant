from app.models import Issue, DiagnosticResult

def analyze(results: list[DiagnosticResult]) -> list[Issue]:
    issues = []
    by_name = {r.test_name: r for r in results}
    gw, dns, ping, trace = (by_name.get(n) for n in ("Gateway Test", "DNS Test", "Ping Test", "Traceroute Test"))
    ping_replied = ping is not None and (ping.status == "PASS" or "Ping replies received" in ping.summary)
    if gw and gw.status != "PASS":
        if ping_replied:
            issues.append(Issue("Low", "Gateway did not answer ping",
                "The target still replied, so the router is probably blocking ping.",
                ["No action is needed if browsing works."]))
        else:
            issues.append(Issue("Critical", "Default gateway unreachable",
                "No gateway was confirmed and no ping reply came from the target.",
                ["Check Wi-Fi/Ethernet connectivity.", "Verify the default gateway using ipconfig /all.", "Check the router and local link."]))
    if ping and ping.status == "WARNING" and ping_replied:
        issues.append(Issue("Medium", "Packet loss detected",
            "Some ping packets did not get a reply.",
            ["Run the ping test again.", "Check the Wi-Fi signal or cable.", "Stop large downloads and retest."]))
    if dns and dns.status == "FAIL":
        issues.append(Issue("High", "DNS resolution failure",
            "The hostname could not be resolved. This may indicate a resolver, configuration or domain-name problem.",
            ["Inspect configured DNS servers.", "Try nslookup example.com.", "Check DNS-server reachability."]))
    if ping and ping.status == "FAIL":
        if gw and gw.status == "PASS":
            issues.append(Issue("Medium", "Destination did not answer ping",
                "The gateway answered but the target did not. The target may be offline or block ICMP.",
                ["Verify the hostname/IP.", "Compare with DNS and TCP port checks.", "Do not treat ping failure alone as proof of internet outage."]))
        else:
            issues.append(Issue("Medium", "Ping test unsuccessful",
                "No ping response was confirmed; the test alone cannot establish the cause.",
                ["Check local connectivity.", "Repeat the test.", "Consider ICMP filtering."]))
    if trace and trace.status in ("FAIL", "WARNING"):
        issues.append(Issue("Low", "Traceroute incomplete",
            "Some routers suppress traceroute responses, so missing hops do not necessarily mean forwarding has failed.",
            ["Review the last responding hop.", "Compare with TCP port and ping tests."]))
    return issues

def health_score(results):
    if not results: return 0
    weights = {"Gateway Test": 25, "DNS Test": 25, "Ping Test": 20, "TCP Port Check": 15, "Traceroute Test": 10, "Network Adapter Info": 5}
    score, total = 0, 0
    for r in results:
        w = weights.get(r.test_name, 5)
        total += w
        score += w * (1 if r.status in ("PASS", "INFO") else .5 if r.status == "WARNING" else 0)
    return round(score/total*100) if total else 0