"""Professional Windows-first Tkinter dashboard for network diagnostics."""

import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from app.config import APP_NAME, DEFAULT_TARGET
from app.diagnostics import (
    network_info, gateway_test, ping_test, dns_test, traceroute_test,
    port_test, download_speed_test,
)
from app.analysis import analyze, health_score
from app.storage import initialize, save_result, recent_results
from app.reporting import export_reports
from app.utils import validate_target

# Visual theme: deep navy workspace, restrained blue accent, high-contrast input.
BG = "#0b1220"
PANEL = "#111c2e"
CARD = "#17263d"
CARD_ALT = "#1b2d47"
TEXT = "#f3f6fc"
MUTED = "#a8b7cc"
BLUE = "#3478f6"
BLUE_HOVER = "#2563eb"
INPUT_BG = "#ffffff"
INPUT_FG = "#172033"
BORDER = "#293b55"


class Dashboard:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1150x700")
        try:
            self.root.state("zoomed")  # open maximized on Windows
        except tk.TclError:
            pass
        self.root.minsize(1000, 640)
        self.root.configure(bg=BG)
        self.root.option_add("*Font", ("Segoe UI", 10))
        initialize()

        self.events = queue.Queue()
        self.results = []
        self.issues = []
        self.busy = False
        self.monitoring = False
        self.samples = []  # latency values; None means no reply
        self._styles()
        self._build()
        self.root.after(100, self._poll)

    def _styles(self):
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure("TFrame", background=BG)
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        s.configure("Muted.TLabel", background=BG, foreground=MUTED)
        s.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        s.configure("CardTitle.TLabel", background=CARD, foreground=MUTED, font=("Segoe UI", 9, "bold"))
        s.configure("CardValue.TLabel", background=CARD, foreground=TEXT, font=("Segoe UI", 20, "bold"))
        s.configure("TButton", background=CARD_ALT, foreground=TEXT, padding=(12, 9), borderwidth=0,
                    font=("Segoe UI", 9, "bold"), focusthickness=0)
        s.map("TButton", background=[("active", BLUE_HOVER), ("disabled", "#263247")],
              foreground=[("disabled", "#7f8da3")])
        s.configure("Accent.TButton", background=BLUE, foreground="#ffffff", padding=(16, 10),
                    font=("Segoe UI", 10, "bold"))
        s.map("Accent.TButton", background=[("active", BLUE_HOVER), ("disabled", "#263247")])
        s.configure("Treeview", background="#0f1a2b", foreground=TEXT,
                    fieldbackground="#0f1a2b", rowheight=32, borderwidth=0,
                    font=("Segoe UI", 9))
        s.configure("Treeview.Heading", background=CARD_ALT, foreground=TEXT,
                    font=("Segoe UI", 9, "bold"), padding=(9, 9), relief="flat")
        s.map("Treeview", background=[("selected", "#244b83")], foreground=[("selected", "#ffffff")])
        s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
        s.configure("TNotebook.Tab", background=PANEL, foreground=MUTED,
                    padding=(17, 10), font=("Segoe UI", 9, "bold"))
        s.map("TNotebook.Tab", background=[("selected", BLUE)], foreground=[("selected", "#ffffff")])
        s.configure("Vertical.TScrollbar", background=CARD_ALT, troughcolor=PANEL, bordercolor=PANEL,
                    arrowcolor=TEXT)

    def _build(self):
        # Left sidebar: title, target and every button, stacked from top to bottom.
        side = tk.Frame(self.root, bg=PANEL, width=270, highlightthickness=1,
                        highlightbackground=BORDER)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        main = tk.Frame(self.root, bg=BG)
        main.pack(side="left", fill="both", expand=True)

        tk.Label(side, text="NETWORK\nDIAGNOSTIC", bg=PANEL, fg=TEXT, justify="left",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(16, 10))
        tk.Label(side, text="TARGET HOST / IP", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(0, 5))
        # tk.Entry keeps the typed text dark on a white background.
        self.target = tk.StringVar(value=DEFAULT_TARGET)
        self.entry = tk.Entry(side, textvariable=self.target,
                              bg=INPUT_BG, fg=INPUT_FG, insertbackground=INPUT_FG,
                              selectbackground="#c9dcff", selectforeground=INPUT_FG,
                              relief="flat", bd=0, highlightthickness=1,
                              highlightbackground="#d5deea", highlightcolor=BLUE,
                              font=("Segoe UI", 11),
                              disabledbackground="#e7ebf2", disabledforeground="#64748b")
        self.entry.pack(fill="x", padx=18, ipady=6)
        self.entry.bind("<Return>", lambda _event: self._start("all"))
        self.run_btn = ttk.Button(side, text="Run full diagnostics  →", style="Accent.TButton",
                                  command=lambda: self._start("all"))
        self.run_btn.pack(fill="x", padx=18, pady=(8, 12))

        tk.Label(side, text="QUICK DIAGNOSTICS", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(0, 5))
        actions = [("Ping", "ping"), ("DNS lookup", "dns"), ("Traceroute", "trace"),
                   ("Gateway", "gateway"), ("Adapter info", "info"),
                   ("TCP ports", "ports"), ("Speed test", "speed")]
        self.buttons = []
        for label, act in actions:
            b = ttk.Button(side, text=label, command=lambda a=act: self._start(a))
            b.configure(padding=(12, 5))
            b.pack(fill="x", padx=18, pady=(0, 4))
            self.buttons.append(b)

        tk.Label(side, text="GROUP 09  |  READ-ONLY", bg=PANEL, fg="#71839d",
                 font=("Segoe UI", 8, "bold")).pack(side="bottom", pady=(4, 10))
        ttk.Button(side, text="Refresh history", command=self._show_history).pack(
            side="bottom", fill="x", padx=18, pady=(4, 0))
        ttk.Button(side, text="Export TXT + CSV + PDF", command=self._export).pack(
            side="bottom", fill="x", padx=18)

        # Status line and summary cards
        self.status = tk.StringVar(value="Ready — enter a host or IP address to begin.")
        tk.Label(main, textvariable=self.status, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=20, pady=(12, 6))
        cards = tk.Frame(main, bg=BG)
        cards.pack(fill="x", padx=16, pady=(0, 12))
        self.card_values = {}
        for key, caption, initial in [
            ("internet", "CONNECTIVITY", "Not tested"),
            ("latency", "AVG. LATENCY", "— ms"),
            ("loss", "PACKET LOSS", "— %"),
            ("health", "NETWORK HEALTH", "— / 100"),
        ]:
            box = tk.Frame(cards, bg=CARD, padx=14, pady=10,
                           highlightthickness=1, highlightbackground=BORDER)
            box.pack(side="left", fill="both", expand=True, padx=4)
            tk.Label(box, text=caption, bg=CARD, fg=MUTED,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w")
            value = tk.Label(box, text=initial, bg=CARD, fg=TEXT,
                             font=("Segoe UI", 17, "bold"))
            value.pack(anchor="w", pady=(4, 0))
            self.card_values[key] = value

        # Workspace tabs
        self.tabs = ttk.Notebook(main)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(0, 14))
        results_tab = tk.Frame(self.tabs, bg=PANEL)
        findings_tab = tk.Frame(self.tabs, bg=PANEL)
        monitor_tab = tk.Frame(self.tabs, bg=PANEL)
        history_tab = tk.Frame(self.tabs, bg=PANEL)
        self.tabs.add(results_tab, text="  Diagnostic results  ")
        self.tabs.add(findings_tab, text="  Findings & advice  ")
        self.tabs.add(monitor_tab, text="  Latency monitor  ")
        self.tabs.add(history_tab, text="  History & reports  ")

        table_wrap = tk.Frame(results_tab, bg=PANEL)
        table_wrap.pack(fill="both", expand=True, padx=13, pady=(13, 8))
        cols = ("test", "status", "target", "summary")
        self.tree = ttk.Treeview(table_wrap, columns=cols, show="headings", selectmode="browse", height=3)
        headings = {"test": ("DIAGNOSTIC TEST", 175), "status": ("STATUS", 90),
                    "target": ("TARGET", 170), "summary": ("RESULT SUMMARY", 400)}
        for col, (label, width) in headings.items():
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, minwidth=90, anchor="w", stretch=(col == "summary"))
        yscroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")
        self.tree.tag_configure("PASS", foreground="#5de09a")
        self.tree.tag_configure("FAIL", foreground="#ff8585")
        self.tree.tag_configure("WARNING", foreground="#ffd166")
        self.tree.tag_configure("INFO", foreground="#8dbdff")
        self.tree.tag_configure("ERROR", foreground="#ff8585")

        detail_head = tk.Label(results_tab, text="SELECTED TEST OUTPUT", bg=PANEL, fg=MUTED,
                               font=("Segoe UI", 8, "bold"))
        detail_head.pack(anchor="w", padx=15, pady=(4, 4))
        self.detail = self._text_area(results_tab, height=5)
        self.detail.pack(fill="x", padx=13, pady=(0, 13))
        self.tree.bind("<<TreeviewSelect>>", self._show_selected_detail)

        self.findings = self._text_area(findings_tab)
        self.findings.pack(fill="both", expand=True, padx=14, pady=14)
        self.graph = tk.Canvas(monitor_tab, height=240, bg="#0c1728",
                               highlightthickness=1, highlightbackground=BORDER)
        self.graph.pack(fill="x", padx=14, pady=(14, 0))
        self.graph.bind("<Configure>", lambda _event: self._draw_graph())
        self.stats = tk.StringVar(value="Min —    Max —    Average —    Jitter —    Lost —")
        tk.Label(monitor_tab, textvariable=self.stats, bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(8, 0))
        self.monitor = self._text_area(monitor_tab, height=5)
        self.monitor.pack(fill="both", expand=True, padx=14, pady=(14, 8))
        ttk.Button(monitor_tab, text="Start 20-second latency sample",
                   command=self._monitor_start).pack(anchor="e", padx=14, pady=(0, 12))
        self.history = self._text_area(history_tab)
        self.history.pack(fill="both", expand=True, padx=14, pady=14)

        self._show_history()

    @staticmethod
    def _text_area(parent, height=12):
        frame = tk.Frame(parent, bg="#0c1728", highlightthickness=1, highlightbackground=BORDER)
        text = tk.Text(frame, height=height, bg="#0c1728", fg=TEXT,
                       insertbackground=TEXT, selectbackground="#244b83",
                       selectforeground="#ffffff", relief="flat", wrap="word",
                       padx=13, pady=11, font=("Cascadia Mono", 9),
                       undo=True, maxundo=100)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        frame.text_widget = text
        return frame

    @staticmethod
    def _widget_text(frame):
        return frame.text_widget

    def _set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.run_btn.configure(state=state)
        self.entry.configure(state=state)
        for button in self.buttons:
            button.configure(state=state)

    def _start(self, action):
        if self.busy:
            return
        target = self.target.get().strip()
        if action != "info" and not target:
            messagebox.showwarning("Target required", "Enter a hostname or IP address.", parent=self.root)
            self.entry.focus_set()
            return
        if action != "info":
            try:
                target = validate_target(target)
            except ValueError as exc:
                messagebox.showwarning("Invalid target", str(exc), parent=self.root)
                self.entry.focus_set()
                return
        self.results, self.issues = [], []
        self.tree.delete(*self.tree.get_children())
        self._widget_text(self.detail).delete("1.0", "end")
        self._set_busy(True)
        self.status.set("Preparing diagnostic checks…")
        threading.Thread(target=self._worker, args=(action, target), daemon=True).start()

    def _worker(self, action, target):
        funcs = {"ping": lambda: ping_test(target), "dns": lambda: dns_test(target),
                 "trace": lambda: traceroute_test(target), "gateway": gateway_test,
                 "info": network_info, "ports": lambda: port_test(target),
                 "speed": download_speed_test}
        sequence = [("info", network_info), ("gateway", gateway_test),
                    ("ping", lambda: ping_test(target)), ("dns", lambda: dns_test(target)),
                    ("trace", lambda: traceroute_test(target)), ("ports", lambda: port_test(target))]
        try:
            jobs = sequence if action == "all" else [(action, funcs[action])]
            for name, fn in jobs:
                self.events.put(("status", f"Running {name.replace('_', ' ').title()}…"))
                result = fn()
                self.events.put(("result", result))
            if action == "speed":
                self.events.put(("status", "Download speed test complete."))
            self.events.put(("done", None))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def _poll(self):
        try:
            while True:
                typ, payload = self.events.get_nowait()
                if typ == "status":
                    self.status.set(payload)
                elif typ == "result":
                    result = payload
                    self.results.append(result)
                    save_result(result)
                    self.tree.insert("", "end", values=(result.test_name, result.status,
                                     result.target or "Local device", result.summary), tags=(result.status,))
                    detail = self._widget_text(self.detail)
                    detail.insert("end", f"{result.test_name}  [{result.status}]\n{result.summary}\n{result.details}\n\n")
                    detail.see("end")
                    if result.test_name == "Ping Test":
                        import re
                        match = re.search(r"Average latency: ([\d.]+) ms", result.summary)
                        if match:
                            self.card_values["latency"].configure(text=match.group(1) + " ms")
                        match = re.search(r"Packet loss: (\d+)%", result.summary)
                        if match:
                            self.card_values["loss"].configure(text=match.group(1) + "%")
                elif typ == "done":
                    self.issues = analyze(self.results)
                    score = health_score(self.results)
                    self.card_values["health"].configure(text=f"{score} / 100")
                    ping_ok = any(r.test_name == "Ping Test" and (r.status == "PASS" or "Ping replies received" in r.summary) for r in self.results)
                    self.card_values["internet"].configure(text="Reachable" if ping_ok else "Unconfirmed")
                    self._show_findings()
                    self._show_history()
                    self._set_busy(False)
                    self.status.set(f"Completed {len(self.results)} diagnostic test(s).")
                elif typ == "sample":
                    self.samples.append(payload)
                    self._draw_graph()
                    self._show_stats()
                elif typ == "monitor_done":
                    self.monitoring = False
                elif typ == "monitor":
                    text = self._widget_text(self.monitor)
                    text.insert("end", payload)
                    text.see("end")
                elif typ == "error":
                    self._set_busy(False)
                    self.status.set("Diagnostic error")
                    messagebox.showerror("Diagnostic error", payload, parent=self.root)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _show_selected_detail(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        if len(values) < 4:
            return
        # The complete command output remains in the details area; this selected-row
        # summary makes it easy to identify which result is being reviewed.
        text = self._widget_text(self.detail)
        text.insert("end", f"\nSelected: {values[0]} — {values[1]}\n{values[3]}\n")

    def _show_findings(self):
        text = self._widget_text(self.findings)
        text.delete("1.0", "end")
        score = health_score(self.results)
        text.insert("end", f"NETWORK HEALTH SCORE: {score}/100\n\n")
        if not self.issues:
            text.insert("end", "No rule-based issues were identified in the completed tests.\n")
        for issue in self.issues:
            text.insert("end", f"[{issue.severity}] {issue.title}\n{issue.explanation}\n")
            for recommendation in issue.recommendations:
                text.insert("end", f"   • {recommendation}\n")
            text.insert("end", "\n")
        text.insert("end", "INTERPRETATION NOTE\nICMP filtering and non-responsive traceroute hops can produce failed probes even when some network services work. Consider all tests together.\n")

    def _show_stats(self):
        replies = [v for v in self.samples if v is not None]
        lost = len(self.samples) - len(replies)
        if not replies:
            self.stats.set(f"Min —    Max —    Average —    Jitter —    Lost {lost}")
            return
        # Jitter: the average change between one reply and the next.
        changes = [abs(b - a) for a, b in zip(replies, replies[1:])]
        jitter = sum(changes) / len(changes) if changes else 0
        self.stats.set(f"Min {min(replies):.0f} ms    Max {max(replies):.0f} ms    "
                       f"Average {sum(replies) / len(replies):.1f} ms    "
                       f"Jitter {jitter:.1f} ms    Lost {lost}")

    def _draw_graph(self):
        g = self.graph
        g.delete("all")
        width, height = g.winfo_width(), g.winfo_height()
        left, right, top, bottom = 55, width - 20, 30, height - 30
        replies = [v for v in self.samples if v is not None]
        highest = max(replies + [50]) * 1.2  # leave some space above the line

        g.create_text(left, 14, anchor="w", fill=TEXT, font=("Segoe UI", 9, "bold"),
                      text="LATENCY (ms)    red X = no reply")
        for i in range(5):  # horizontal grid lines with values
            y = bottom - (bottom - top) * i / 4
            g.create_line(left, y, right, y, fill=BORDER)
            g.create_text(left - 8, y, anchor="e", fill=MUTED, text=f"{highest * i / 4:.0f}")
        g.create_text(right, 14, anchor="e", fill=MUTED, text="sample number (1 to 20)")

        previous = None
        for number, value in enumerate(self.samples):
            x = left + (right - left) * number / 19
            g.create_text(x, bottom + 9, fill=MUTED, font=("Segoe UI", 7), text=str(number + 1))
            if value is None:
                g.create_text(x, bottom - 10, fill="#ff8585", text="X", font=("Segoe UI", 11, "bold"))
                previous = None
                continue
            y = bottom - (bottom - top) * value / highest
            if previous:
                g.create_line(previous[0], previous[1], x, y, fill=BLUE, width=2)
            g.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#5de09a", outline="")
            previous = (x, y)

    def _monitor_start(self):
        if self.busy:
            messagebox.showinfo("Diagnostics running", "Wait for the current diagnostic to finish.", parent=self.root)
            return
        if self.monitoring:
            return
        try:
            target = validate_target(self.target.get().strip() or "1.1.1.1")
        except ValueError as exc:
            messagebox.showwarning("Invalid target", str(exc), parent=self.root)
            return
        self.monitoring = True
        self.samples = []
        self._draw_graph()
        self._show_stats()
        text = self._widget_text(self.monitor)
        text.delete("1.0", "end")
        text.insert("end", "Sampling ping latency once per second for 20 seconds…\n\n")

        def worker():
            import time, re, subprocess, platform
            for index in range(20):
                cmd = ["ping", "-n", "1", target] if platform.system() == "Windows" else ["ping", "-c", "1", target]
                number = None
                try:
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3, shell=False)
                    match = re.search(r"time[=<]([\d.]+)\s*ms", proc.stdout, re.I)
                    number = float(match.group(1)) if match else None
                    value = f"{match.group(1)} ms" if match else "No reply"
                except Exception:
                    value = "Timeout / error"
                self.events.put(("sample", number))
                self.events.put(("monitor", f"{index + 1:02d}s     {value}\n"))
                time.sleep(1)
            self.events.put(("monitor", "\nMonitoring sample complete.\n"))
            self.events.put(("monitor_done", None))

        threading.Thread(target=worker, daemon=True).start()

    def _show_history(self):
        text = self._widget_text(self.history)
        text.delete("1.0", "end")
        rows = recent_results()
        if not rows:
            text.insert("end", "No saved diagnostic history yet. Run a test to create your first record.\n")
            return
        text.insert("end", "TIMESTAMP  |  TEST  |  STATUS  |  TARGET  |  SUMMARY\n")
        text.insert("end", "─" * 100 + "\n")
        for row in rows:
            text.insert("end", " | ".join(str(value) for value in row) + "\n")

    def _export(self):
        if not self.results:
            messagebox.showinfo("No results", "Run a diagnostic first.", parent=self.root)
            return
        try:
            paths = export_reports(self.results, self.issues, health_score(self.results))
            messagebox.showinfo("Reports exported", "\n".join(str(path) for path in paths if path), parent=self.root)
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc), parent=self.root)


def run_app():
    root = tk.Tk()
    Dashboard(root)
    root.mainloop()