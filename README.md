# Network Troubleshooting and Intelligent Diagnostic Assistant
**Group 9 | Computer Networks Semester Project | Windows desktop application**

## Updated interface
- High-contrast target input: typed text is dark on a white field for clear visibility.
- Refined dark navy dashboard with consistent spacing, readable cards, improved tabs and scrollbars.
- Resizable desktop layout with a minimum supported window size.
- Diagnostic output, findings, latency monitoring, and saved history.

## Features
- Local network configuration and default gateway checks.
- Ping, DNS lookup, traceroute and TCP port connectivity tests.
- Basic download-speed measurement.
- Repeated latency monitoring.
- Local subnet device discovery only if separately implemented/authorized.
- Rule-based issue detection and troubleshooting recommendations.
- SQLite diagnostic history.
- TXT and CSV reports; PDF export when ReportLab is installed.
- Read-only diagnostics: the application does not change network settings.

## Requirements
- Windows 10/11
- Python 3.10+
- VS Code recommended

## Setup
Open this folder in VS Code, then run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, use:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Use
1. Enter a hostname or IP address in the white target field. Text is displayed in dark ink for readability.
2. Run All or choose an individual diagnostic.
3. Review results and findings tabs.
4. Use Monitoring to sample latency over time.
5. Export reports from the bottom-right button.

## Notes
- A failed ping does not prove the internet is down: ICMP can be filtered.
- Traceroute hops may not reply even when forwarding works.
- Download-speed measurement reflects the selected server and network path, not a guaranteed ISP speed test.
- PDF and charts require optional dependencies; core diagnostics do not.
