import sys
import time
import datetime
import os
import fnmatch
import subprocess
import threading
import tkinter as tk
import webbrowser
import math
import colorsys
import urllib.parse
import re

missing_packages = []

try:
    import pyaudio
except ModuleNotFoundError:
    missing_packages.append("pyaudio")

try:
    import numpy as np
except ModuleNotFoundError:
    missing_packages.append("numpy")

try:
    import pyttsx3
except ModuleNotFoundError:
    missing_packages.append("pyttsx3")

try:
    import speech_recognition as sr
except ModuleNotFoundError:
    missing_packages.append("SpeechRecognition")

try:
    import ollama
except ModuleNotFoundError:
    missing_packages.append("ollama")

try:
    import pywhatkit
except ModuleNotFoundError:
    missing_packages.append("pywhatkit")

try:
    import pyautogui
except ModuleNotFoundError:
    missing_packages.append("pyautogui")

try:
    import psutil
except ModuleNotFoundError:
    missing_packages.append("psutil")

try:
    from duckduckgo_search import DDGS
except ModuleNotFoundError:
    missing_packages.append("duckduckgo-search")

# NEW: reliable window discovery/focus for the Phone Link automation below
try:
    import pygetwindow as gw
except ModuleNotFoundError:
    missing_packages.append("pygetwindow")

# NEW: UI Automation driver -- lets us click actual named controls inside
# Phone Link instead of guessing keystrokes/coordinates
try:
    from pywinauto import Desktop
    from pywinauto.findwindows import ElementNotFoundError
except ModuleNotFoundError:
    missing_packages.append("pywinauto")

# NEW: tiny local web server powering the phone <-> Jarvis bridge
try:
    from flask import Flask, request, jsonify, Response
except ModuleNotFoundError:
    missing_packages.append("flask")

# NEW: needed so Flask can serve HTTPS (self-signed). Phone browsers block
# microphone/speech-recognition access on plain HTTP for any host other
# than localhost, so the bridge has to be HTTPS even on your own LAN.
try:
    import OpenSSL
except ModuleNotFoundError:
    missing_packages.append("pyopenssl")

# NEW: system volume control (Windows Core Audio API)
try:
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL, CoInitialize, CoUninitialize
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
except ModuleNotFoundError:
    missing_packages.append("pycaw")
    missing_packages.append("comtypes")

# NEW: screen brightness control
try:
    import screen_brightness_control as sbc
except ModuleNotFoundError:
    missing_packages.append("screen-brightness-control")

# NEW: browser automation + authenticated PDF download/extraction for PESU Academy
try:
    import requests
except ModuleNotFoundError:
    missing_packages.append("requests")

try:
    from selenium import webdriver
    from selenium.common.exceptions import TimeoutException, WebDriverException
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import Select, WebDriverWait
except ModuleNotFoundError:
    missing_packages.append("selenium")

try:
    from pypdf import PdfReader
except ModuleNotFoundError:
    missing_packages.append("pypdf")

if missing_packages:
    print("\nJARVIS dependency check failed.")
    print("This Python environment is missing:")
    for package in missing_packages:
        print(f"  - {package}")
    print("\nInstall them into the same Python you used to run Jarvis:")
    print(f'"{sys.executable}" -m pip install {" ".join(missing_packages)}')
    print("\nIf PyAudio fails to build on Windows, install pipwin first and then PyAudio:")
    print(f'"{sys.executable}" -m pip install pipwin')
    print(f'"{sys.executable}" -m pipwin install pyaudio')
    sys.exit(1)

# ====================================================================
# SYSTEM CONFIGURATIONS
# ====================================================================

CONTACTS = {
    "rahul": "+919876543210",
    "aman": "+919988776655",
    "dad": "+919111222333",
    "shreyas khot": "+919380818570",
    "mother": "+919845088151",
    "siddaram": "+916363834143",
    "putturaj pm": "+919148559759",
    "Vijay pes": "+917676311267"
}

SEARCH_DIRECTORIES = [
    os.path.expanduser("~/Desktop"),
    os.path.expanduser("~/Downloads"),
    os.path.expanduser("~/Documents"),
    os.path.expanduser("~/Pictures"),
    os.path.expanduser("~/Pictures/Screenshots")
]

APPLICATIONS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "chrome": "chrome.exe",
    "task manager": "taskmgr.exe"
}

PESU_ACADEMY_URL = "https://www.pesuacademy.com/Academy/"
PESU_DOWNLOAD_DIR = os.path.join(os.path.expanduser("~/Downloads"), "Jarvis_PESU")
PESU_AUTOMATION_PROFILE_DIR = os.path.join(
    os.path.expanduser("~"),
    ".jarvis",
    "pesu_chrome_profile"
)
PESU_CREDENTIAL_FILE = os.environ.get(
    "PESU_CREDENTIAL_FILE",
    os.path.join(os.path.expanduser("~"), ".jarvis", "pesu_credentials.txt")
)
PESU_CHROME_USER_DATA_DIR = os.environ.get(
    "PESU_CHROME_USER_DATA_DIR",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "User Data")
)
PESU_CHROME_PROFILE = os.environ.get("PESU_CHROME_PROFILE", "Default")
PESU_USERNAME = os.environ.get("PESU_USERNAME", "").strip()
PESU_PASSWORD = os.environ.get("PESU_PASSWORD", "").strip()

ui = None
start_time = time.time()

# Thread-safe pipeline for background worker communication
ui_log_queue = []
current_ui_state = "standby"

# ====================================================================
# IRON MAN HUD – FULL REPLICA UI ENGINE
# ====================================================================

class IronManHUD:
    def __init__(self, root):
        self.root = root
        self.root.title("J.A.R.V.I.S // IRON MAN HUD SYSTEM")
        self.root.geometry("1280x720")
        self.root.configure(bg="#000d1a")
        self.root.resizable(False, False)

        self.phase = 0.0

        # ── single full-screen canvas ──
        self.canvas = tk.Canvas(self.root, bg="#000d1a", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self._mount_widgets()
        self._render_frame()

    # ------------------------------------------------------------------
    # WIDGET OVERLAY
    # ------------------------------------------------------------------
    def _mount_widgets(self):
        # ── right-side social/app list ──
        self.right_frame = tk.Frame(self.root, bg="#000d1a")
        self.canvas.create_window(1185, 310, window=self.right_frame, width=165, height=300)

        links = [
            ("VKontakte",  "https://vk.com"),
            ("Mail.ru",     "https://mail.ru"),
            ("Yandex",      "https://yandex.ru"),
            ("Turbobid",    "https://turbobid.ru"),
            ("Twitter",     "https://twitter.com"),
            ("Facebook",    "https://facebook.com"),
            ("YouTube",     "https://youtube.com"),
            ("TechCrunch",  "https://techcrunch.com"),
            ("3d mix",      "https://3dmix.ru"),
            ("Only Paper",  "https://only-paper.ru"),
        ]
        for label, url in links:
            btn = tk.Button(
                self.right_frame, text=label,
                font=("Courier New", 8), fg="#00cfff", bg="#000d1a",
                activebackground="#002244", activeforeground="#ffffff",
                relief="flat", anchor="w", padx=4,
                command=lambda u=url: webbrowser.open(u)
            )
            btn.pack(fill="x", pady=1)

        # ── left diagnostics log ──
        self.left_frame = tk.Frame(self.root, bg="#000d1a")
        self.canvas.create_window(60, 310, window=self.left_frame, width=105, height=260)
        tk.Label(self.left_frame, text="SYSTEM LOG", font=("Courier New", 7, "bold"),
                 fg="#00aaff", bg="#000d1a").pack()
        self.terminal = tk.Text(
            self.left_frame, bg="#000a14", fg="#00cfff",
            font=("Courier New", 7), state="disabled",
            wrap="word", highlightthickness=0, bd=0
        )
        self.terminal.pack(fill="both", expand=True)

        # ── bottom app-launch bar ──
        self.bottom_frame = tk.Frame(self.root, bg="#000d1a")
        self.canvas.create_window(640, 690, window=self.bottom_frame, width=600, height=38)
        app_icons = [("NOTE", "notepad"), ("CALC", "calculator"),
                     ("PAINT", "paint"), ("CHROME", "chrome"), ("TASK", "task manager")]
        for icon_text, app_key in app_icons:
            btn = tk.Button(
                self.bottom_frame, text=icon_text,
                font=("Courier New", 7, "bold"), fg="#00cfff", bg="#001428",
                activebackground="#00cfff", activeforeground="#000d1a",
                relief="flat", width=8, height=1,
                command=lambda a=app_key: subprocess.Popen(APPLICATIONS[a])
            )
            btn.pack(side="left", padx=6)

    # ------------------------------------------------------------------
    # MAIN RENDER LOOP
    # ------------------------------------------------------------------
    def _render_frame(self):
        global ui_log_queue
        self.phase += 0.08
        self.canvas.delete("dyn")

        if ui_log_queue:
            self.terminal.config(state="normal")
            while ui_log_queue:
                log_item = ui_log_queue.pop(0)
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                self.terminal.insert("end", f"[{ts}] {log_item}\n")
            self.terminal.see("end")
            self.terminal.config(state="disabled")

        self._draw_background_grid()
        self._draw_header()
        self._draw_center_reactor()
        self._draw_left_panel()
        self._draw_right_panel()
        self._draw_top_thumbnails()
        self._draw_weather_module()
        self._draw_bottom_bar()
        self._draw_project_banner()

        self.root.after(40, self._render_frame)

    # ------------------------------------------------------------------
    # BACKGROUND GRID
    # ------------------------------------------------------------------
    def _draw_background_grid(self):
        for y in range(0, 720, 18):
            self.canvas.create_line(0, y, 1280, y, fill="#001a2e", width=1, tags="dyn")
        for x in range(0, 1280, 36):
            self.canvas.create_line(x, 0, x, 720, fill="#00111f", width=1, tags="dyn")

        self.canvas.create_rectangle(4, 4, 1276, 716, outline="#003355", width=2, tags="dyn")
        self.canvas.create_rectangle(8, 8, 1272, 712, outline="#001e33", width=1, tags="dyn")

    # ------------------------------------------------------------------
    # HEADER BAR
    # ------------------------------------------------------------------
    def _draw_header(self):
        now = datetime.datetime.now()
        self.canvas.create_line(0, 50, 1280, 50, fill="#004477", width=1, tags="dyn")
        self.canvas.create_line(0, 52, 1280, 52, fill="#001e33", width=1, tags="dyn")

        for x in range(0, 1280, 20):
            h = 6 if x % 100 == 0 else 3
            self.canvas.create_line(x, 50, x, 50 + h, fill="#005588", width=1, tags="dyn")
            if x % 100 == 0 and 200 < x < 1080:
                self.canvas.create_text(x, 44, text=f"{x//20:02d}",
                                        font=("Courier New", 5), fill="#004466", tags="dyn")

        self.canvas.create_text(35, 28, text=now.strftime("%B").upper(),
                                font=("Courier New", 9, "bold"), fill="#0088bb", tags="dyn")
        self.canvas.create_text(35, 42, text=now.strftime("%d"),
                                font=("Courier New", 22, "bold"), fill="#00cfff", tags="dyn")

        self.canvas.create_text(640, 28, text="IRON MAN",
                                font=("Courier New", 26, "bold"), fill="#00cfff", tags="dyn")

        self.canvas.create_text(1230, 20, text="STARK INDU", font=("Courier New", 10, "bold"),
                                fill="#0088bb", anchor="e", tags="dyn")
        self.canvas.create_text(1230, 33, text="TRIES", font=("Courier New", 10, "bold"),
                                fill="#0088bb", anchor="e", tags="dyn")

    # ------------------------------------------------------------------
    # CENTER REACTOR
    # ------------------------------------------------------------------
    def _draw_center_reactor(self):
        global current_ui_state
        if current_ui_state == "standby":
            C = "#00cfff"; D = "#003a5c"; CORE = "#00cfff"
        elif current_ui_state == "listening":
            C = "#ff2222"; D = "#440000"; CORE = "#ff4444"
        else:
            hue = (time.time() * 0.5) % 1.0
            r, g, b = colorsys.hsv_to_rgb(hue, 1.0, 1.0)
            C    = f'#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}'
            D    = f'#{int(r*60):02x}{int(g*60):02x}{int(b*60):02x}'
            CORE = "#ffffff"

        cx, cy = 640, 370

        # Outer decorative rings ── Fixed Ovals
        for r, w, dash in [(195, 1, (4,6)), (185, 2, None), (170, 1, (2,8))]:
            kw = {"outline": D, "width": w, "tags": "dyn"}
            if dash: kw["dash"] = dash
            self.canvas.create_oval(cx-r, cy-r, cx+r, cy+r, **kw)

        p = self.phase
        segs = [
            (200, 200, p*55,   110, C, 3),
            (200, 200, p*55+150, 60, D, 2),
            (200, 200, p*55+240, 80, C, 1),
            (175, 175, -p*70,  130, C, 3),
            (175, 175, -p*70+170,80, D, 2),
            (155, 155, p*40,    90, D, 2),
            (155, 155, p*40+130,70, C, 2),
            (135, 135, -p*60,  100, C, 3),
            (135, 135, -p*60+160,60,D, 1),
        ]
        for rx, ry, start, ext, color, width in segs:
            self.canvas.create_arc(
                cx-rx, cy-ry, cx+rx, cy+ry,
                start=start, extent=ext,
                outline=color, style="arc", width=width, tags="dyn"
            )

        for i in range(10, 0, -1):
            wave = math.sin(p - i * 0.35) * 5
            rx   = 28 + i * 12 + wave
            ry   = rx * 0.28
            dy   = cy + 8 - i * 1.5
            alpha = "#003355" if i % 2 == 0 else "#005577"
            self.canvas.create_oval(cx-rx, dy-ry, cx+rx, dy+ry,
                                    outline=alpha, width=1, tags="dyn")

        self.canvas.create_oval(cx-50, cy-50, cx+50, cy+50, outline=C, width=2, tags="dyn")
        self.canvas.create_oval(cx-38, cy-38, cx+38, cy+38, outline=D, width=1, tags="dyn")

        glow_r = int(18 + math.sin(p * 2) * 4)
        self.canvas.create_oval(cx-glow_r, cy-glow_r, cx+glow_r, cy+glow_r,
                                fill=CORE, outline=C, width=2, tags="dyn")
        self.canvas.create_oval(cx-8, cy-8, cx+8, cy+8,
                                fill="#ffffff", outline="#aaffff", tags="dyn")

        self.canvas.create_text(cx, cy-68, text="FLIGHT", font=("Courier New", 9, "bold"),
                                fill=C, tags="dyn")

        now = datetime.datetime.now()
        self.canvas.create_text(cx, cy-105, text=now.strftime("%H:%M"),
                                font=("Courier New", 32, "bold"), fill=C, tags="dyn")
        self.canvas.create_text(cx, cy-75, text=now.strftime("%S"),
                                font=("Courier New", 12), fill=D, tags="dyn")

        diag_x = cx - 145
        self.canvas.create_text(diag_x, cy - 80, text="SYSTEM\nDIAGNOSTICS",
                                font=("Courier New", 7, "bold"), fill=C, tags="dyn", justify="center")

        self.canvas.create_arc(cx-210, cy-130, cx-30, cy+50,
                               start=30, extent=120, outline=C, style="arc", width=2, tags="dyn")

        try:
            bat   = psutil.sensors_battery()
            bpct  = int(bat.percent) if bat else 100
        except Exception:
            bpct = 100

        bx, by = cx - 135, cy + 60
        self.canvas.create_text(bx, by, text="POWER", font=("Courier New", 7, "bold"),
                                fill=C, tags="dyn")
        self.canvas.create_text(bx, by + 12, text=f"{bpct}%",
                                font=("Courier New", 10, "bold"), fill=CORE, tags="dyn")
        for i in range(10):
            color = C if i < bpct // 10 else D
            self.canvas.create_rectangle(bx - 40 + i * 9, by + 18,
                                         bx - 33 + i * 9, by + 28,
                                         fill=color, outline=D, tags="dyn")

        ux, uy = cx + 135, cy + 60
        self.canvas.create_text(ux, uy, text="UPLINK", font=("Courier New", 7, "bold"),
                                fill=C, tags="dyn")
        for i, h in enumerate([8, 12, 16, 20, 14, 10]):
            bar_color = C if i > 1 else D
            self.canvas.create_rectangle(ux - 28 + i * 10, uy + 28 - h,
                                         ux - 20 + i * 10, uy + 28,
                                         fill=bar_color, outline=D, tags="dyn")

    # ------------------------------------------------------------------
    # LEFT PANEL (CPU / RAM / IP)
    # ------------------------------------------------------------------
    def _draw_left_panel(self):
        C = "#00cfff"; D = "#003a5c"
        lx = 115

        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory()
            ram_used = ram.used // (1024**3)
            ram_total = ram.total // (1024**3)
            disk = psutil.disk_usage('/')
            disk_used = disk.used // (1024**3)
            disk_total = disk.total // (1024**3)
        except Exception:
            cpu, ram_used, ram_total, disk_used, disk_total = 0, 0, 8, 0, 100

        import socket
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except Exception:
            ip = "127.0.0.1"

        uptime_s = int(time.time() - start_time)
        uptime_str = f"{uptime_s//3600:02d}:{(uptime_s%3600)//60:02d}:{uptime_s%60:02d}"

        rows = [
            ("CPU USAGE", f"{cpu:.0f}%"),
            ("RAM USAGE", f"{ram_used}/{ram_total} GB"),
            ("RAM CACHED",  f"{ram_total - ram_used} GB"),
            ("SWAP SIZE",   "0.0 MB"),
            ("IP ADDRESS",  ip),
            ("UPTIME",      uptime_str),
        ]

        panel_top = 65
        self.canvas.create_text(lx, panel_top, text="DIAGNOSTICS",
                                font=("Courier New", 8, "bold"), fill=C, tags="dyn")
        for i, (label, val) in enumerate(rows):
            y = panel_top + 20 + i * 20
            self.canvas.create_text(lx - 45, y, text=label, anchor="w",
                                    font=("Courier New", 7), fill=D, tags="dyn")
            self.canvas.create_text(lx + 50, y, text=val, anchor="e",
                                    font=("Courier New", 7, "bold"), fill=C, tags="dyn")

        ny = panel_top + 145
        self.canvas.create_text(lx, ny, text="NETWORK", font=("Courier New", 7, "bold"),
                                fill=C, tags="dyn")
        try:
            net = psutil.net_io_counters()
            sent_kb = net.bytes_sent // 1024
            recv_kb = net.bytes_recv // 1024
        except Exception:
            sent_kb = recv_kb = 0

        self.canvas.create_text(lx - 45, ny + 16, anchor="w", tags="dyn",
                                text=f"▲ {sent_kb} KB", font=("Courier New", 7), fill=D)
        self.canvas.create_text(lx - 45, ny + 28, anchor="w", tags="dyn",
                                text=f"▼ {recv_kb} KB", font=("Courier New", 7), fill=C)

        dy = ny + 55
        self.canvas.create_text(lx, dy, text=f"DISK  {disk_used}/{disk_total}GB",
                                font=("Courier New", 7), fill=C, tags="dyn")
        bar_w = 90
        filled = int(bar_w * (disk_used / max(disk_total, 1)))
        self.canvas.create_rectangle(lx - 45, dy + 10, lx + 45, dy + 18,
                                     outline=D, fill="#000d1a", tags="dyn")
        self.canvas.create_rectangle(lx - 45, dy + 10, lx - 45 + filled, dy + 18,
                                     fill=C, outline="", tags="dyn")

        self.canvas.create_line(145, 58, 145, 660, fill="#002244", width=1, tags="dyn")

    # ------------------------------------------------------------------
    # RIGHT PANEL
    # ------------------------------------------------------------------
    def _draw_right_panel(self):
        C = "#00cfff"; D = "#003a5c"
        self.canvas.create_line(1110, 58, 1110, 660, fill="#002244", width=1, tags="dyn")

        self.canvas.create_text(1190, 65, text="CONNECTIONS",
                                font=("Courier New", 8, "bold"), fill=C, tags="dyn")

        px, py = 1190, 560
        self.canvas.create_rectangle(px - 80, py - 20, px + 80, py + 60,
                                     outline=D, fill="#000a14", tags="dyn")
        self.canvas.create_text(px, py - 8, text="PROJECT",
                                font=("Courier New", 7, "bold"), fill=C, tags="dyn")
        self.canvas.create_text(px, py + 10, text="Your project",
                                font=("Courier New", 7), fill=D, tags="dyn")
        self.canvas.create_text(px, py + 24, text="name",
                                font=("Courier New", 7), fill=D, tags="dyn")

        ticker_y = 480
        self.canvas.create_text(1190, ticker_y, text="SYSTEM PULSE",
                                font=("Courier New", 7, "bold"), fill=C, tags="dyn")
        news = ["Opposition blocked.", "Damaged", "plate from th...", "Black-"]
        for i, n in enumerate(news):
            self.canvas.create_text(1190, ticker_y + 14 + i * 13,
                                    text=n, font=("Courier New", 7), fill=D, tags="dyn")

    # ------------------------------------------------------------------
    # TOP IMAGE THUMBNAILS
    # ------------------------------------------------------------------
    def _draw_top_thumbnails(self):
        C = "#00cfff"; D = "#002244"
        self.canvas.create_rectangle(155, 58, 300, 130, outline=C, fill="#001122", tags="dyn")
        self.canvas.create_text(227, 94, text="SURVEILLANCE", font=("Courier New", 8, "bold"), fill=D, tags="dyn")
        self.canvas.create_line(155, 130, 300, 130, fill=C, width=1, tags="dyn")

    # ------------------------------------------------------------------
    # WEATHER MODULE (Updated to current 19°C)
    # ------------------------------------------------------------------
    def _draw_weather_module(self):
        C = "#00cfff"; D = "#003a5c"
        wx, wy = 940, 85

        self.canvas.create_text(wx, wy - 20, text="Weather", font=("Courier New", 9, "bold"), fill=C, tags="dyn")
        self.canvas.create_oval(wx - 45, wy - 10, wx + 45, wy + 80, outline=C, width=2, tags="dyn")
        self.canvas.create_arc(wx - 38, wy - 3, wx + 38, wy + 73, start=-90, extent=210, outline="#0055aa",
                               style="arc", width=3, tags="dyn")
        self.canvas.create_text(wx, wy + 28, text="19°", font=("Courier New", 26, "bold"), fill=C, tags="dyn")
        self.canvas.create_text(wx, wy + 55, text="Sunny", font=("Courier New", 8), fill=D, tags="dyn")
        self.canvas.create_text(wx, wy + 68, text="Troitsa, Russia", font=("Courier New", 7), fill=D, tags="dyn")

    # ------------------------------------------------------------------
    # BOTTOM STATUS BAR
    # ------------------------------------------------------------------
    def _draw_bottom_bar(self):
        global current_ui_state
        C = "#00cfff"
        by = 658

        self.canvas.create_line(0, by, 1280, by, fill="#004477", width=1, tags="dyn")

        now = datetime.datetime.now()
        status = (f"CLOCK: {now.strftime('%H:%M:%S')}   //   "
                  f"JARVIS v14.0 ONLINE   //   "
                  f"GRID INTERFACE: ACTIVE   //   "
                  f"STATE: {current_ui_state.upper()}")
        self.canvas.create_text(500, by + 14, text=status,
                                font=("Courier New", 8, "bold"), fill="#00ff66", tags="dyn")

        for i, label in enumerate(["◎", "◉", "△", "✚", "◎", "↺", "⬡"]):
            ix = 170 + i * 50
            self.canvas.create_oval(ix - 14, by + 4, ix + 14, by + 32, outline=C, fill="#000d1a", tags="dyn")
            self.canvas.create_text(ix, by + 18, text=label, font=("Courier New", 10), fill=C, tags="dyn")

    # ------------------------------------------------------------------
    # PROJECT SEARCH BANNER
    # ------------------------------------------------------------------
    def _draw_project_banner(self):
        C = "#00cfff"; D = "#003a5c"
        bx, by = 300, 630

        self.canvas.create_rectangle(bx, by - 12, bx + 320, by + 12, outline=D, fill="#000a14", tags="dyn")
        self.canvas.create_text(bx + 10, by, text="⌕ GOOGLE SEARCH", anchor="w", font=("Courier New", 8), fill=D, tags="dyn")

        lx2, ly2 = bx, by + 30
        self.canvas.create_text(lx2, ly2, text="Loading", anchor="w", font=("Courier New", 7), fill=D, tags="dyn")
        bar_fill = int(abs(math.sin(self.phase * 0.4)) * 200)
        self.canvas.create_rectangle(lx2 + 65, ly2 - 5, lx2 + 65 + 200, ly2 + 5, outline=D, fill="#000d1a", tags="dyn")
        self.canvas.create_rectangle(lx2 + 65, ly2 - 5, lx2 + 65 + bar_fill, ly2 + 5, fill=C, outline="", tags="dyn")

    def write_log(self, text):
        ui_log_queue.append(text)

    def update_status(self, text, mode="standby"):
        global current_ui_state
        current_ui_state = mode


# ====================================================================
# JARVIS VOICE ENGINE
# ====================================================================

_tts_engine = None
VOICE_MIC_DEVICE_INDEX = None

def write_ui_log(text):
    print(text)
    if ui:
        ui.write_log(text)

def pick_default_input_device():
    audio_driver = None
    try:
        audio_driver = pyaudio.PyAudio()
        default_info = audio_driver.get_default_input_device_info()
        default_index = int(default_info.get("index"))
        default_name = default_info.get("name", "Default microphone")
        write_ui_log(f"Voice mic selected: PyAudio [{default_index}] {default_name}")
        return default_index
    except Exception as e:
        write_ui_log(f"Voice mic selection warning: {e}")
        return None
    finally:
        try:
            if audio_driver:
                audio_driver.terminate()
        except Exception:
            pass

def _get_tts():
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = pyttsx3.init('sapi5')
        voices = _tts_engine.getProperty('voices')
        if voices:
            _tts_engine.setProperty('voice', voices[0].id)
        _tts_engine.setProperty('rate', 170)
        _tts_engine.setProperty('volume', 1.0)
    return _tts_engine

def _sapi_speak(text):
    safe_text = text.replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$speaker.Volume = 100; "
        "$speaker.Rate = 0; "
        f"$speaker.Speak('{safe_text}'); "
        "$speaker.Dispose()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True
    )

# NEW: capture buffer so a remote caller (the phone bridge below) can
# retrieve exactly what Jarvis just said, without changing any of the
# existing ui_speak call sites throughout the command handlers.
_reply_capture_buffer = []
_reply_capture_lock = threading.Lock()

def ui_speak(text):
    print(f"Jarvis: {text}")
    if ui:
        ui.write_log(f"Jarvis: {text}")

    with _reply_capture_lock:
        _reply_capture_buffer.append(text)

    try:
        _sapi_speak(text)
        return
    except Exception as e:
        if ui:
            ui.write_log(f"Windows speaker error: {e}")

    try:
        engine = _get_tts()
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        if ui:
            ui.write_log(f"pyttsx3 speaker error: {e}")

def ui_listen(r, mic_device_index=None):
    if ui:
        ui.update_status("Listening...", "listening")
    print("Listening...")

    try:
        with sr.Microphone(device_index=mic_device_index) as source:
            if ui:
                ui.write_log("Purging channel cache & stabilizing room baseline...")

            r.energy_threshold = 300
            r.dynamic_energy_threshold = True
            r.pause_threshold = 0.8
            r.non_speaking_duration = 0.4
            r.adjust_for_ambient_noise(source, duration=1.0)

            if ui:
                ui.write_log(
                    f"Audio interface optimized. energy_threshold={r.energy_threshold:.0f}. "
                    f"Record buffer active."
                )

            audio = r.listen(source, timeout=6, phrase_time_limit=8)

        if ui:
            ui.update_status("Processing...", "working")
        query = r.recognize_google(audio, language='en-in')
        if ui:
            ui.write_log(f"User: '{query}'")
        return query.lower()
    except sr.WaitTimeoutError:
        if ui:
            ui.write_log("Listening window timed out. No speech registered.")
        return "none"
    except sr.UnknownValueError:
        if ui:
            ui.write_log("Audio stream captured but speech was not clear enough to transcribe.")
        return "none"
    except sr.RequestError as e:
        if ui:
            ui.write_log(f"Speech API request failed (check your internet connection): {e}")
        return "none"
    except Exception as e:
        import traceback
        if ui:
            ui.write_log(f"Audio capture block execution error: {e}")
            ui.write_log(traceback.format_exc())
        return "none"

# ====================================================================
# FEATURE FUNCTIONS
# ====================================================================

# ----------------------------------------------------------------------
# NEW: small window-management helpers used by the Phone Link caller.
# These poll for the window instead of blindly sleeping a fixed amount,
# so timing doesn't depend on how fast Phone Link happens to load.
# ----------------------------------------------------------------------
def _wait_for_window(title_substring, timeout=12, poll=0.5):
    """Poll until a window whose title contains title_substring appears.
    Returns the pygetwindow window object, or None if it never shows up."""
    elapsed = 0.0
    while elapsed < timeout:
        try:
            matches = [w for w in gw.getAllWindows() if title_substring.lower() in w.title.lower()]
        except Exception:
            matches = []
        if matches:
            return matches[0]
        time.sleep(poll)
        elapsed += poll
    return None

def _focus_window(win):
    try:
        if win.isMinimized:
            win.restore()
        win.activate()
        time.sleep(0.4)
        return True
    except Exception as e:
        write_ui_log(f"Window focus error: {e}")
        return False


def call_friend_via_phonelink(user_command):
    """
    Places a call through Phone Link.

    IMPORTANT LIMITATION: Microsoft doesn't publish an official URI or API to
    directly trigger a call in Phone Link, unlike pywhatkit for WhatsApp Web.
    So this drives the real UI via Windows UI Automation (pywinauto) --
    finding actual named controls (a Calls tab, a dial/search field, a Call
    button) -- instead of guessing keystrokes blindly. If Phone Link's control
    names differ on your install/version, run dump_phonelink_controls() (see
    bottom of this file) once to see the real names and tell me what changes.

    This requires: your phone Bluetooth-paired to the PC, and Phone Link's
    Calls feature already set up and working manually at least once.
    """
    cleaned_command = user_command.lower().replace("sidharam", "siddaram").replace("siddharam", "siddaram")
    target_contact = "none"
    for contact_name in CONTACTS.keys():
        if contact_name in cleaned_command:
            target_contact = contact_name
            break

    if target_contact == "none":
        ui_speak("I couldn't identify the contact in your database, sir.")
        return

    phone_number = CONTACTS[target_contact]
    ui_speak(f"Bridging communication line to {target_contact.capitalize()}, boss.")

    called = False

    try:
        # 1. Launch Phone Link itself. The bare URI reliably opens the app
        #    (it's the ?number=... variants that aren't real/documented).
        os.system("start ms-phone:")
        write_ui_log("Phone Link launch command issued. Waiting for its window...")

        # 2. Wait for the window instead of a blind sleep -- more reliable
        #    across different machine speeds/cold-starts.
        phone_win = _wait_for_window("Phone Link", timeout=12)
        if phone_win is None:
            write_ui_log("Phone Link window did not appear within 12 seconds.")
            ui_speak("Phone Link didn't open in time, sir. Is it installed?")
            return

        if not _focus_window(phone_win):
            ui_speak("Couldn't bring Phone Link to the front, sir.")
            return

        write_ui_log(f"Phone Link window focused: '{phone_win.title}'")
        time.sleep(1.0)

        # 3. Drive the real UI Automation tree -- target controls by name
        #    instead of guessing pixel coordinates/keystrokes.
        try:
            app_window = Desktop(backend="uia").window(title_re=".*Phone Link.*")
            app_window.set_focus()

            # Candidate names cover different Phone Link layouts/versions.
            # Log which one actually matched so we can trim this list later.
            for candidate in ["Calls", "Calls tab", "Call"]:
                try:
                    calls_tab = app_window.child_window(title=candidate, control_type="ListItem")
                    if calls_tab.exists(timeout=1):
                        calls_tab.click_input()
                        write_ui_log(f"Clicked Calls tab (matched '{candidate}').")
                        break
                except ElementNotFoundError:
                    continue
            time.sleep(1.0)

            dial_field = None
            for candidate in ["Search contacts and numbers", "Enter a number", "Search", "Phone number"]:
                try:
                    field = app_window.child_window(title=candidate, control_type="Edit")
                    if field.exists(timeout=1):
                        dial_field = field
                        write_ui_log(f"Found dial field (matched '{candidate}').")
                        break
                except ElementNotFoundError:
                    continue

            if dial_field is not None:
                dial_field.click_input()
                dial_field.type_keys(phone_number, with_spaces=True)
                time.sleep(0.8)

                for candidate in ["Call", "Dial", "Call number"]:
                    try:
                        call_button = app_window.child_window(title=candidate, control_type="Button")
                        if call_button.exists(timeout=1):
                            call_button.click_input()
                            called = True
                            write_ui_log(f"Clicked call button (matched '{candidate}').")
                            break
                    except ElementNotFoundError:
                        continue

                if not called:
                    write_ui_log("No explicit Call button matched -- falling back to Enter key.")
                    pyautogui.press('enter')
                    time.sleep(0.5)
                    pyautogui.press('enter')
                    called = True
            else:
                write_ui_log("Could not locate a dial/search field via UI Automation.")

        except Exception as e:
            write_ui_log(f"UI Automation navigation error: {e}")

        # 4. Last-resort fallback: same blind keystroke sequence as before,
        #    only used if UI Automation couldn't find the real controls.
        if not called:
            write_ui_log("Falling back to blind keystroke sequence (Ctrl+F, type, Enter, Enter).")
            pyautogui.hotkey('ctrl', 'f')
            time.sleep(0.4)
            pyautogui.write(phone_number, interval=0.04)
            time.sleep(0.8)
            pyautogui.press('enter')
            time.sleep(0.8)
            pyautogui.press('enter')
            called = True

        ui_speak(f"Call command sent to {target_contact.capitalize()}, sir. Check your phone screen.")

    except Exception as e:
        write_ui_log(f"Phone Link call error: {e}")
        ui_speak("Automated Phone Link call pipeline hit a roadblock.")


def dump_phonelink_controls():
    """
    One-off DIAGNOSTIC helper -- not called automatically.
    Run it manually (see the --dump-phonelink flag at the bottom of this
    file) with Phone Link already open, to print every control name/type
    pywinauto can see. Use that output to correct the candidate name lists
    inside call_friend_via_phonelink for your specific Phone Link version.
    """
    try:
        app_window = Desktop(backend="uia").window(title_re=".*Phone Link.*")
        app_window.set_focus()
        app_window.print_control_identifiers()
    except Exception as e:
        print(f"Could not dump Phone Link controls: {e}")


def create_file_and_transmit_via_whatsapp(user_command):
    target_contact = "none"
    for contact_name in CONTACTS.keys():
        if contact_name in user_command:
            target_contact = contact_name
            break
    if target_contact == "none":
        ui_speak("I couldn't identify the contact, sir.")
        return
    ui_speak("Initializing text environment, boss.")
    try:
        subprocess.Popen("notepad.exe")
        time.sleep(2.5)
        message_content = "hlo how are u doing"
        pyautogui.typewrite(message_content, interval=0.05)
        time.sleep(1.0)
        filename = f"{target_contact.capitalize()}_Message.txt"
        pyautogui.press('alt'); time.sleep(0.3); pyautogui.press('f')
        time.sleep(0.3); pyautogui.press('a'); time.sleep(1.5)
        pyautogui.press('backspace'); time.sleep(0.2)
        pyautogui.typewrite(filename, interval=0.1); time.sleep(0.5)
        pyautogui.press('enter')
        ui_speak(f"File saved as {filename}, sir.")
        phone_number = CONTACTS[target_contact]
        ui_speak(f"Transmitting to {target_contact.capitalize()} now.")
        pywhatkit.sendwhatmsg_instantly(
            phone_number,
            f"Sir, I generated a text asset: '{message_content}'",
            wait_time=15, tab_close=True
        )
        ui_speak("Transmission complete, boss.")
    except Exception as e:
        ui_speak("Automated sequence hit a roadblock.")

def launch_app_by_name(user_command):
    app_name = next(app for app in APPLICATIONS.keys() if app in user_command)
    ui_speak(f"Opening {app_name.capitalize()}, sir.")
    try:
        subprocess.Popen(APPLICATIONS[app_name])
        if app_name == "notepad" and ("create" in user_command or "name" in user_command):
            raw_target = user_command.split("named")[-1].replace("dot", ".").strip()
            clean_name = raw_target.replace(" ", "").strip()
            if not clean_name.endswith(".c") and "." not in clean_name:
                clean_name = f"{clean_name}.c"
            time.sleep(2.5); pyautogui.hotkey('ctrl', 'n'); time.sleep(0.5)
            if clean_name.endswith(".c"):
                pyautogui.typewrite(
                    "#include <stdio.h>\n\nint main() {\n    printf(\"Hello Boss!\\n\");\n    return 0;\n}\n",
                    interval=0.01
                )
            time.sleep(1.0); pyautogui.press('alt'); time.sleep(0.3)
            pyautogui.press('f'); time.sleep(0.3); pyautogui.press('a'); time.sleep(1.5)
            pyautogui.press('backspace'); time.sleep(0.2)
            pyautogui.typewrite(clean_name, interval=0.1); time.sleep(0.5)
            pyautogui.press('enter')
            ui_speak(f"Saved as {clean_name}, boss.")
    except Exception:
        pass

def open_local_file(user_command):
    target_string = user_command.lower()
    for word in ["open", "the", "file", "photo", "image", "screenshot"]:
        target_string = target_string.replace(word, "")
    clean_target = target_string.strip()
    if not clean_target:
        return
    valid_ext = [".pdf", ".jpg", ".jpeg", ".png", ".webp", ".py", ".c", ".txt"]
    matched = []
    for directory in SEARCH_DIRECTORIES:
        if not os.path.exists(directory):
            continue
        for root, dirs, files in os.walk(directory):
            for file in files:
                if fnmatch.fnmatch(file.lower(), f"*{clean_target}*"):
                    if any(file.lower().endswith(e) for e in valid_ext):
                        matched.append(os.path.join(root, file))
    if matched:
        ui_speak(f"Opening {os.path.basename(matched[0])}, sir.")
        os.startfile(matched[0])

def search_the_live_web(query):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=3))
            if results:
                return "\n".join([r['body'] for r in results])
    except Exception:
        pass
    return "No live context retrieved."


# ====================================================================
# PESU ACADEMY AUTOMATION
# ====================================================================

def _env_flag(name, default=False):
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _pesu_pdf_files():
    if not os.path.isdir(PESU_DOWNLOAD_DIR):
        return set()
    return {
        os.path.join(PESU_DOWNLOAD_DIR, f)
        for f in os.listdir(PESU_DOWNLOAD_DIR)
        if f.lower().endswith(".pdf")
    }


def _pesu_get_credentials():
    username = os.environ.get("PESU_USERNAME", PESU_USERNAME).strip()
    password = os.environ.get("PESU_PASSWORD", PESU_PASSWORD).strip()
    if username and password:
        return username, password

    if os.path.exists(PESU_CREDENTIAL_FILE):
        try:
            values = {}
            with open(PESU_CREDENTIAL_FILE, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]
            for line in lines:
                if "=" in line:
                    key, value = line.split("=", 1)
                    values[key.strip().upper()] = value.strip()
            if "PESU_USERNAME" in values and "PESU_PASSWORD" in values:
                return values["PESU_USERNAME"], values["PESU_PASSWORD"]
            if len(lines) >= 2:
                return lines[0], lines[1]
        except Exception as e:
            write_ui_log(f"Could not read PESU credential file: {e}")

    return "", ""


def _pesu_short_webdriver_error(error):
    return str(error).splitlines()[0] if str(error).splitlines() else str(error)


def _pesu_fresh_profile_dir():
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(PESU_AUTOMATION_PROFILE_DIR, "sessions", f"run_{stamp}_{os.getpid()}")


def _pesu_make_chrome_options(use_saved_profile=True, automation_profile_dir=None):
    os.makedirs(PESU_DOWNLOAD_DIR, exist_ok=True)
    options = ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")
    options.add_argument("--remote-debugging-pipe")
    options.add_experimental_option("detach", True)

    if _env_flag("PESU_HEADLESS", False):
        options.add_argument("--headless=new")

    prefs = {
        "download.default_directory": os.path.abspath(PESU_DOWNLOAD_DIR),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
        "credentials_enable_service": True,
        "profile.password_manager_enabled": True,
    }
    options.add_experimental_option("prefs", prefs)

    if use_saved_profile and os.path.isdir(PESU_CHROME_USER_DATA_DIR):
        options.add_argument(f"--user-data-dir={PESU_CHROME_USER_DATA_DIR}")
        options.add_argument(f"--profile-directory={PESU_CHROME_PROFILE}")
        write_ui_log(f"PESU automation using Chrome profile: {PESU_CHROME_PROFILE}")
    else:
        profile_dir = automation_profile_dir or PESU_AUTOMATION_PROFILE_DIR
        os.makedirs(profile_dir, exist_ok=True)
        options.add_argument(f"--user-data-dir={profile_dir}")
        write_ui_log(f"PESU automation using Jarvis Chrome profile: {profile_dir}")

    return options


def _pesu_start_driver():
    saved_username, saved_password = _pesu_get_credentials()
    use_saved_profile = _env_flag("PESU_USE_CHROME_PROFILE", not (saved_username and saved_password))
    attempts = []

    if use_saved_profile:
        attempts.append(("saved Chrome profile", True, None))
    attempts.append(("Jarvis persistent profile", False, PESU_AUTOMATION_PROFILE_DIR))
    attempts.append(("fresh Jarvis session profile", False, _pesu_fresh_profile_dir()))

    last_error = None
    for label, saved_profile, profile_dir in attempts:
        try:
            return webdriver.Chrome(options=_pesu_make_chrome_options(saved_profile, profile_dir))
        except WebDriverException as e:
            last_error = e
            write_ui_log(f"PESU Chrome start failed with {label}: {_pesu_short_webdriver_error(e)}")
            if saved_profile:
                write_ui_log(
                    "Saved Chrome profile could not be attached. Close Chrome, or set "
                    "PESU_USERNAME/PESU_PASSWORD so Jarvis can use its own profile."
                )

    raise last_error


def _pesu_wait_ready(driver, timeout=30):
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
    except TimeoutException:
        write_ui_log("PESU page did not report readyState=complete before timeout.")


def _pesu_first_visible(driver, selectors):
    for by, value in selectors:
        try:
            for element in driver.find_elements(by, value):
                if element.is_displayed():
                    return element
        except Exception:
            continue
    return None


def _pesu_is_login_page(driver):
    username = _pesu_first_visible(driver, [
        (By.ID, "j_scriptusername"),
        (By.NAME, "j_username"),
        (By.CSS_SELECTOR, "input[placeholder*='Username']"),
    ])
    password = _pesu_first_visible(driver, [
        (By.ID, "passwordField"),
        (By.NAME, "j_password"),
        (By.CSS_SELECTOR, "input[type='password']"),
    ])
    return username is not None or password is not None


def _pesu_wait_for_login_completion(driver, timeout=180):
    deadline = time.time() + timeout
    while time.time() < deadline:
        _pesu_wait_ready(driver, timeout=5)
        if not _pesu_is_login_page(driver):
            write_ui_log(f"PESU login appears complete. Current URL: {driver.current_url}")
            return True
        time.sleep(1)
    return False


def _pesu_login_if_needed(driver):
    driver.get(PESU_ACADEMY_URL)
    _pesu_wait_ready(driver)
    time.sleep(1)

    if not _pesu_is_login_page(driver):
        write_ui_log("PESU Academy opened with an existing logged-in session.")
        return True

    username = _pesu_first_visible(driver, [
        (By.ID, "j_scriptusername"),
        (By.NAME, "j_username"),
        (By.CSS_SELECTOR, "input[placeholder*='Username']"),
    ])
    password = _pesu_first_visible(driver, [
        (By.ID, "passwordField"),
        (By.NAME, "j_password"),
        (By.CSS_SELECTOR, "input[type='password']"),
    ])

    if username is None or password is None:
        ui_speak("PESU login page changed, sir. I could not find the username and password fields.")
        return False

    saved_username, saved_password = _pesu_get_credentials()

    if saved_username and saved_password:
        username.clear()
        username.send_keys(saved_username)
        password.clear()
        password.send_keys(saved_password)
        write_ui_log("PESU credentials loaded from Jarvis credential settings.")
    else:
        username.click()
        time.sleep(0.5)
        password.click()
        time.sleep(1.0)
        existing_user = (username.get_attribute("value") or "").strip()
        existing_pass = (password.get_attribute("value") or "").strip()
        if not existing_user or not existing_pass:
            ui_speak(
                "I opened PESU Academy, sir. Please let Chrome fill your saved login, "
                "or sign in manually. I will continue once the dashboard opens."
            )
            return _pesu_wait_for_login_completion(driver, timeout=180)
        write_ui_log("PESU saved browser credentials appear to be autofilled.")

    try:
        sign_in = _pesu_first_visible(driver, [
            (By.CSS_SELECTOR, "button[id^='postloginform']"),
            (By.CSS_SELECTOR, "button[type='submit']"),
            (By.XPATH, "//button[contains(translate(., 'SIGNIN', 'signin'), 'sign in')]"),
        ])
        if sign_in is not None:
            driver.execute_script("arguments[0].removeAttribute('disabled');", sign_in)
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", sign_in)
            time.sleep(0.2)
            sign_in.click()
        else:
            password.send_keys(Keys.ENTER)
    except Exception as e:
        write_ui_log(f"PESU sign-in click failed, using Enter fallback: {e}")
        password.send_keys(Keys.ENTER)

    if _pesu_wait_for_login_completion(driver, timeout=180):
        return True

    ui_speak("I could not confirm the PESU login, sir. Please check the browser window.")
    return False


def _pesu_normalize(text):
    text = (text or "").replace("-", " ").replace("_", " ")
    return re.sub(r"\s+", " ", text).strip().lower()


def _pesu_visible_page_text(driver):
    try:
        return _pesu_normalize(driver.find_element(By.TAG_NAME, "body").text)
    except Exception:
        return _pesu_normalize(driver.page_source)


def _pesu_candidate_text(element):
    parts = []
    for getter in [
        lambda e: e.text,
        lambda e: e.get_attribute("aria-label"),
        lambda e: e.get_attribute("title"),
        lambda e: e.get_attribute("href"),
        lambda e: e.get_attribute("onclick"),
    ]:
        try:
            value = getter(element)
            if value:
                parts.append(value)
        except Exception:
            pass
    return _pesu_normalize(" ".join(parts))


def _pesu_match_score(text, aliases):
    if not text:
        return 0
    best = 0
    for alias in aliases:
        alias_norm = _pesu_normalize(alias)
        words = [w for w in re.split(r"[^a-z0-9]+", alias_norm) if w]
        if not words:
            continue
        if alias_norm in text:
            best = max(best, 100 + len(words) * 10)
        elif all(word in text for word in words):
            best = max(best, 50 + len(words) * 5)
    return best


def _pesu_click_element(driver, element):
    target = element
    try:
        target = element.find_element(
            By.XPATH,
            "./ancestor-or-self::*[self::a or self::button or @role='button' "
            "or contains(@class,'btn') or contains(@class,'card') "
            "or contains(@class,'tile') or @onclick][1]"
        )
    except Exception:
        pass

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", target)
    time.sleep(0.25)
    try:
        target.click()
    except Exception:
        driver.execute_script("arguments[0].click();", target)
    time.sleep(1.2)
    _pesu_wait_ready(driver, timeout=10)


def _pesu_click_best_match(driver, aliases, step_label, timeout=30):
    deadline = time.time() + timeout
    scanned_bottom = False

    while time.time() < deadline:
        candidates = []
        try:
            elements = driver.find_elements(
                By.XPATH,
                "//a|//button|//*[@role='button']|//*[@onclick]|"
                "//*[contains(@class,'card') or contains(@class,'tile') or contains(@class,'course')]"
            )
        except Exception:
            elements = []

        for element in elements:
            try:
                if not element.is_displayed():
                    continue
                text = _pesu_candidate_text(element)
                score = 0
                if re.search(rf"\bunit\s+{unit}\b", text) or re.search(rf"\bunit\s+{re.escape(roman)}\b", text):
                    score = 160
                else:
                    score = _pesu_match_score(text, aliases)
                if score:
                    tag = (element.tag_name or "").lower()
                    if tag in {"a", "button"}:
                        score += 15
                    candidates.append((score, len(text), element, text[:120]))
            except Exception:
                continue

        if candidates:
            candidates.sort(key=lambda item: (-item[0], item[1]))
            for score, _, element, text in candidates[:4]:
                try:
                    write_ui_log(f"PESU matched {step_label}: '{text}' (score {score})")
                    _pesu_click_element(driver, element)
                    return True
                except Exception as e:
                    write_ui_log(f"PESU click candidate failed for {step_label}: {e}")

        try:
            at_bottom = driver.execute_script(
                "return Math.ceil(window.scrollY + window.innerHeight) >= document.body.scrollHeight"
            )
            if at_bottom:
                if scanned_bottom:
                    driver.execute_script("window.scrollTo(0, 0);")
                    scanned_bottom = False
                else:
                    scanned_bottom = True
            else:
                driver.execute_script("window.scrollBy(0, Math.max(window.innerHeight * 0.8, 450));")
        except Exception:
            pass
        time.sleep(0.8)

    write_ui_log(f"PESU could not find step: {step_label}")
    return False


PESU_NUMBER_WORDS = {
    "one": 1, "first": 1, "1st": 1,
    "two": 2, "second": 2, "2nd": 2,
    "three": 3, "third": 3, "3rd": 3,
    "four": 4, "fourth": 4, "4th": 4,
    "five": 5, "fifth": 5, "5th": 5,
    "six": 6, "sixth": 6, "6th": 6,
    "seven": 7, "seventh": 7, "7th": 7,
    "eight": 8, "eighth": 8, "8th": 8,
    "nine": 9, "ninth": 9, "9th": 9,
    "ten": 10, "tenth": 10, "10th": 10,
}

PESU_ROMAN_TO_INT = {
    "i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5,
    "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10,
}

PESU_INT_TO_ROMAN = {v: k for k, v in PESU_ROMAN_TO_INT.items()}

PESU_RESOURCE_HEADERS = {
    "av summary": ["av summary", "summary"],
    "live videos": ["live videos", "live video", "videos", "video"],
    "slides": ["slides", "slide", "ppt", "presentation", "pdf"],
    "notes": ["notes", "note"],
    "assignments": ["assignments", "assignment"],
    "qb": ["qb", "question bank", "questionbank"],
    "qa": ["qa", "questions answers", "question answer"],
}

PESU_KNOWN_SUBJECTS = [
    ("constitutional law cyber law ip law professional ethics", [
        "constitutional law cyber law ip law professional ethics",
        "constitutional law",
        "cyber law",
        "professional ethics",
    ]),
    ("problem solving with c", [
        "problem solving with c",
        "problem solving c",
        "programming in c",
        "c programming",
    ]),
    ("engineering mechanics statics", [
        "engineering mechanics statics",
        "engineering mechanics",
        "mechanics statics",
        "mechanics-statics",
        "statics",
    ]),
    ("engineering chemistry", [
        "engineering chemistry",
        "chemistry",
    ]),
    ("electronic principles and devices", [
        "electronic principles and devices",
        "electronic principles",
        "electronics principles",
        "epd",
    ]),
    ("engineering mathematics ii", [
        "engineering mathematics ii",
        "engineering mathematics 2",
        "engineering maths 2",
        "mathematics ii",
        "maths ii",
    ]),
]

PESU_COMMAND_NOISE_PATTERNS = [
    r"\bgoogle chrome\b",
    r"\bchrome\b",
    r"\bplay store\b",
    r"\bbrowser\b",
    r"\bwebsite\b",
    r"\btab\b",
    r"\bopen\b",
    r"\bgo to\b",
    r"\bgoto\b",
    r"\bplease\b",
    r"\bjarvis\b",
    r"\bpesu\b",
    r"\bacademy\b",
    r"\bmy courses\b",
    r"\bcourses\b",
    r"\bcourse\b",
    r"\bsection\b",
    r"\bsubject\b",
    r"\bpart\b",
]


def _pesu_clean_command_text(text):
    cleaned = _pesu_normalize(text)
    for pattern in PESU_COMMAND_NOISE_PATTERNS:
        cleaned = re.sub(pattern, " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _pesu_known_subject_from_command(command):
    text = _pesu_clean_command_text(command)
    matches = []
    for canonical, aliases in PESU_KNOWN_SUBJECTS:
        for alias in aliases:
            alias_norm = _pesu_normalize(alias)
            if re.search(rf"\b{re.escape(alias_norm)}\b", text):
                matches.append((len(alias_norm), canonical))
    if matches:
        matches.sort(reverse=True)
        return matches[0][1]
    return ""


def _pesu_number_from_token(token):
    token = _pesu_normalize(token)
    if not token:
        return None
    token = re.sub(r"(?<=\d)(st|nd|rd|th)$", "", token)
    if token.isdigit():
        return int(token)
    if token in PESU_NUMBER_WORDS:
        return PESU_NUMBER_WORDS[token]
    if token in PESU_ROMAN_TO_INT:
        return PESU_ROMAN_TO_INT[token]
    return None


def _pesu_parse_number_match(match):
    if not match:
        return None
    for group in match.groups():
        value = _pesu_number_from_token(group or "")
        if value is not None:
            return value
    return None


def _pesu_extract_subject_phrase(command):
    known_subject = _pesu_known_subject_from_command(command)
    if known_subject:
        return known_subject

    text = _pesu_clean_command_text(command)
    cut_points = []
    for pattern in [
        r"\b(unit|chapter|module)\b",
        r"\b(unit|chapter|module)\s+(?:[ivx]+|\d+|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\b",
        r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th)?)\s+(slide|slides|pdf|note|notes|assignment|assignments|qb|qa|video|videos)\b",
        r"\b(slide|slides|pdf|note|notes|assignment|assignments|qb|qa|video|videos)\b",
    ]:
        match = re.search(pattern, text)
        if match:
            cut_points.append(match.start())

    subject = text[:min(cut_points)] if cut_points else text
    subject = re.sub(r"\bsem(?:ester)?\s*-?\s*(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", " ", subject)
    subject = re.sub(r"\b(open|go to|goto|pesu|academy|my|courses|course|section|subject|part|please|jarvis|and|then|google|chrome|play|store|browser|website|tab)\b", " ", subject)
    subject = re.sub(r"\b(summarize|summarise|summary|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\b", " ", subject)
    return re.sub(r"\s+", " ", subject).strip()


def _pesu_subject_aliases(subject):
    subject = _pesu_normalize(subject)
    aliases = [subject] if subject else []
    if "mechanics" in subject and "statics" in subject:
        aliases.extend(["engineering mechanics statics", "engineering mechanics-statics", "mechanics statics"])
    if "chemistry" in subject:
        aliases.extend(["engineering chemistry", "chemistry"])
    if "math" in subject:
        aliases.extend(["engineering mathematics", "engineering mathematics ii", "mathematics"])
    if "problem" in subject and "c" in subject:
        aliases.extend(["problem solving with c", "problem solving c"])
    if "law" in subject:
        aliases.extend(["constitutional law cyber law ip law professional ethics"])
    return list(dict.fromkeys([alias for alias in aliases if alias]))


def _pesu_parse_academy_request(user_command):
    command = _pesu_clean_command_text(user_command)

    semester = 2
    sem_match = re.search(
        r"\bsem(?:ester)?\s*-?\s*(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
        command,
    )
    parsed_semester = _pesu_parse_number_match(sem_match)
    if parsed_semester:
        semester = parsed_semester

    unit = None
    unit_match = re.search(
        r"\b(?:unit|chapter|module)\s+([ivx]+|\d+|one|two|three|four|five|six|seven|eight|nine|ten|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\b",
        command,
    )
    parsed_unit = _pesu_parse_number_match(unit_match)
    if parsed_unit:
        unit = parsed_unit
    elif re.search(r"\b(unit|chapter|module)\b", command):
        unit = 1

    resource_kind = "slides"
    if any(word in command for word in ["note", "notes"]):
        resource_kind = "notes"
    elif any(word in command for word in ["assignment", "assignments"]):
        resource_kind = "assignments"
    elif "question bank" in command or "qb" in command:
        resource_kind = "qb"
    elif "qa" in command or "question answer" in command:
        resource_kind = "qa"
    elif "live video" in command or "videos" in command or "video" in command:
        resource_kind = "live videos"
    elif "av summary" in command:
        resource_kind = "av summary"
    elif "pdf" in command:
        resource_kind = "pdf"
    elif "slide" in command or "slides" in command or "ppt" in command:
        resource_kind = "slides"

    item_index = 1
    ordinal_pattern = r"(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th)?|\d+)"
    resource_words = r"(slide|slides|pdf|note|notes|assignment|assignments|qb|qa|video|videos|summary)"
    item_match = re.search(rf"\b{ordinal_pattern}\s+{resource_words}\b", command)
    parsed_item = _pesu_parse_number_match(item_match)
    if parsed_item:
        item_index = parsed_item

    subject = _pesu_extract_subject_phrase(user_command)
    if not subject and "mechanics" in command and "statics" in command:
        subject = "engineering mechanics statics"
    if not subject and "chemistry" in command:
        subject = "engineering chemistry"

    return {
        "semester": semester,
        "subject": subject,
        "unit": unit,
        "resource_kind": resource_kind,
        "item_index": item_index,
        "summarize": any(word in command for word in ["summarize", "summarise", "summary"]),
    }


def _pesu_looks_like_academy_command(user_command):
    command = _pesu_normalize(user_command)
    if "pesu" in command and any(word in command for word in ["academy", "course", "unit", "slide", "pdf", "notes", "mechanics", "chemistry"]):
        return True
    has_study_target = any(word in command for word in ["unit", "chapter", "module", "slide", "slides", "pdf", "notes"])
    has_subject_hint = any(word in command for word in ["chemistry", "mechanics", "mathematics", "physics", "problem solving", "constitutional law"])
    return has_study_target and has_subject_hint


def _pesu_open_my_courses(driver):
    visible_text = _pesu_visible_page_text(driver)
    if "select semester" in visible_text and "course code" in visible_text:
        return True
    opened = _pesu_click_best_match(
        driver,
        ["my courses", "courses", "course section"],
        "course section",
        timeout=20,
    )
    if not opened:
        return False
    deadline = time.time() + 25
    while time.time() < deadline:
        visible_text = _pesu_visible_page_text(driver)
        if "select semester" in visible_text and "course code" in visible_text:
            return True
        time.sleep(0.8)
    return True


def _pesu_select_semester(driver, semester, subject_aliases=None):
    subject_aliases = subject_aliases or []
    label = f"Sem-{semester}"
    select_element = None
    deadline = time.time() + 30

    while time.time() < deadline and select_element is None:
        try:
            selects = driver.find_elements(By.XPATH, "//select")
            for candidate in selects:
                if not candidate.is_displayed():
                    continue
                option_text = _pesu_normalize(" ".join(option.text for option in Select(candidate).options))
                if "sem" in option_text or "semester" in option_text:
                    select_element = candidate
                    break
        except Exception:
            pass
        if select_element is None:
            time.sleep(0.5)

    if select_element is None:
        write_ui_log("PESU semester dropdown was not found.")
        return False

    selector = Select(select_element)
    chosen_text = None
    target_norms = {
        _pesu_normalize(label),
        _pesu_normalize(f"semester {semester}"),
        _pesu_normalize(f"sem {semester}"),
    }

    for option in selector.options:
        option_text = option.text.strip()
        option_norm = _pesu_normalize(option_text)
        if option_norm in target_norms or f"sem {semester}" in option_norm:
            chosen_text = option_text
            break

    if not chosen_text:
        write_ui_log(f"PESU semester option {label} was not found.")
        return False

    selector.select_by_visible_text(chosen_text)
    driver.execute_script(
        "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
        select_element,
    )
    write_ui_log(f"PESU selected semester: {chosen_text}")

    time.sleep(1.5)
    if subject_aliases:
        deadline = time.time() + 25
        while time.time() < deadline:
            page_text = _pesu_normalize(driver.page_source)
            if any(_pesu_match_score(page_text, [alias]) for alias in subject_aliases):
                return True
            time.sleep(0.8)

    return True


def _pesu_open_subject(driver, subject, timeout=30):
    aliases = _pesu_subject_aliases(subject)
    if not aliases:
        ui_speak("Please include the subject name, sir.")
        return False

    deadline = time.time() + timeout
    while time.time() < deadline:
        candidates = []
        try:
            rows = driver.find_elements(By.XPATH, "//table//tr[td]")
        except Exception:
            rows = []

        for row in rows:
            try:
                if not row.is_displayed():
                    continue
                row_text = _pesu_candidate_text(row)
                score = _pesu_match_score(row_text, aliases)
                if score:
                    candidates.append((score, row, row_text[:140]))
            except Exception:
                continue

        if candidates:
            candidates.sort(key=lambda item: -item[0])
            for score, row, row_text in candidates[:3]:
                try:
                    write_ui_log(f"PESU matched subject row: '{row_text}' (score {score})")
                    cells = row.find_elements(By.XPATH, "./td")
                    target = cells[1] if len(cells) > 1 else row
                    _pesu_click_element(driver, target)
                    WebDriverWait(driver, 25).until(
                        lambda d: "course units" in _pesu_normalize(d.page_source)
                    )
                    return True
                except Exception as e:
                    write_ui_log(f"PESU subject row click failed: {e}")

        time.sleep(0.8)

    return _pesu_click_best_match(driver, aliases, subject, timeout=10)


def _pesu_select_unit(driver, unit):
    if not unit:
        return True

    roman = PESU_INT_TO_ROMAN.get(unit, str(unit))
    aliases = [
        f"unit {unit}",
        f"unit {roman}",
        f"unit {unit}:",
        f"unit {roman}:",
        f"chapter {unit}",
        f"module {unit}",
    ]

    deadline = time.time() + 30
    while time.time() < deadline:
        candidates = []
        try:
            elements = driver.find_elements(
                By.XPATH,
                "//*[self::a or self::button or self::li or self::div or self::span]"
            )
        except Exception:
            elements = []

        for element in elements:
            try:
                if not element.is_displayed():
                    continue
                text = _pesu_candidate_text(element)
                score = _pesu_match_score(text, aliases)
                if score:
                    tag = (element.tag_name or "").lower()
                    if tag in {"a", "button"}:
                        score += 20
                    candidates.append((score, len(text), element, text[:140]))
            except Exception:
                continue

        if candidates:
            candidates.sort(key=lambda item: (-item[0], item[1]))
            for score, _, element, text in candidates[:5]:
                try:
                    write_ui_log(f"PESU matched unit tab: '{text}' (score {score})")
                    _pesu_click_element(driver, element)
                    return True
                except Exception as e:
                    write_ui_log(f"PESU unit click failed: {e}")

        time.sleep(0.8)

    return False


def _pesu_resource_header_aliases(resource_kind):
    if resource_kind == "pdf":
        return PESU_RESOURCE_HEADERS["slides"] + PESU_RESOURCE_HEADERS["notes"]
    return PESU_RESOURCE_HEADERS.get(resource_kind, [resource_kind])


def _pesu_find_resource_table_and_column(driver, resource_kind):
    header_aliases = _pesu_resource_header_aliases(resource_kind)
    try:
        tables = driver.find_elements(By.XPATH, "//table")
    except Exception:
        tables = []

    for table in tables:
        try:
            if not table.is_displayed():
                continue
            headers = table.find_elements(By.XPATH, ".//th")
            header_texts = [_pesu_normalize(header.text) for header in headers]
            if not header_texts or "class" not in " ".join(header_texts):
                continue
            for index, header_text in enumerate(header_texts):
                if _pesu_match_score(header_text, header_aliases):
                    return table, index
        except Exception:
            continue
    return None, None


def _pesu_inspect_opened_pdf(driver, handles_before):
    downloaded_pdf = None
    try:
        for handle in driver.window_handles:
            driver.switch_to.window(handle)
            current_url = driver.current_url
            if ".pdf" in current_url.lower():
                downloaded_pdf = _pesu_download_pdf_from_url(driver, current_url)
                break
            embedded_url = _pesu_find_embedded_pdf_url(driver)
            if embedded_url:
                downloaded_pdf = _pesu_download_pdf_from_url(driver, embedded_url)
                break
    except Exception as e:
        write_ui_log(f"PESU opened-resource inspection failed: {e}")

    try:
        if handles_before:
            driver.switch_to.window(list(driver.window_handles)[-1])
    except Exception:
        pass
    return downloaded_pdf


def _pesu_open_resource_item(driver, resource_kind, item_index):
    table, column_index = _pesu_find_resource_table_and_column(driver, resource_kind)
    if table is None:
        write_ui_log(f"PESU resource table/column not found for {resource_kind}.")
        return None, False

    rows = []
    for row in table.find_elements(By.XPATH, ".//tr[td]"):
        try:
            if not row.is_displayed():
                continue
            cells = row.find_elements(By.XPATH, "./td")
            if len(cells) <= column_index:
                continue
            resource_cell = cells[column_index]
            resource_text = _pesu_normalize(resource_cell.text)
            if resource_text and resource_text != "-":
                rows.append((row, resource_cell))
        except Exception:
            continue

    if not rows:
        write_ui_log(f"No available PESU resources found in {resource_kind}.")
        return None, False

    if item_index < 1 or item_index > len(rows):
        ui_speak(f"I found only {len(rows)} {resource_kind} item(s), sir.")
        return None, False

    row, resource_cell = rows[item_index - 1]
    row_label = ""
    try:
        row_cells = row.find_elements(By.XPATH, "./td")
        row_label = row_cells[0].text.strip() if row_cells else ""
    except Exception:
        pass

    before_files = _pesu_pdf_files()
    handles_before = set(driver.window_handles)
    write_ui_log(f"Opening PESU {resource_kind} item {item_index}: {row_label}")

    target = resource_cell
    try:
        clickables = resource_cell.find_elements(By.XPATH, ".//a|.//button|.//*[@role='button']|.//*[@onclick]")
        visible_clickables = [item for item in clickables if item.is_displayed()]
        if visible_clickables:
            target = visible_clickables[0]
    except Exception:
        pass

    _pesu_click_element(driver, target)

    downloaded = _pesu_wait_for_downloaded_pdf(before_files, timeout=30)
    if downloaded:
        return downloaded, True

    opened_pdf = _pesu_inspect_opened_pdf(driver, handles_before)
    if opened_pdf:
        return opened_pdf, True

    return None, True


def _pesu_navigate_to_requested_material(driver, request):
    subject_aliases = _pesu_subject_aliases(request["subject"])

    ui_speak("Locating course section, sir.")
    if not _pesu_open_my_courses(driver):
        ui_speak("I logged in, but could not open My Courses, sir.")
        return None, False

    ui_speak(f"Selecting semester {request['semester']}, sir.")
    if not _pesu_select_semester(driver, request["semester"], subject_aliases):
        ui_speak(f"I could not select semester {request['semester']}, sir.")
        return None, False

    ui_speak(f"Opening {request['subject']}, sir.")
    if not _pesu_open_subject(driver, request["subject"]):
        ui_speak(f"I could not find {request['subject']} in semester {request['semester']}, sir.")
        return None, False

    if request["unit"]:
        ui_speak(f"Selecting unit {request['unit']}, sir.")
        if not _pesu_select_unit(driver, request["unit"]):
            ui_speak(f"I opened the subject, but could not select unit {request['unit']}, sir.")
            return None, False

    resource_kind = request["resource_kind"]
    item_index = request["item_index"]

    if resource_kind == "pdf":
        pdf_path = _pesu_open_or_download_first_pdf(driver)
        if pdf_path:
            return pdf_path, True
        write_ui_log("No direct PDF candidate found; trying the Slides column as the PDF source.")
        resource_kind = "slides"

    ui_speak(f"Opening {resource_kind} item {item_index}, sir.")
    return _pesu_open_resource_item(driver, resource_kind, item_index)


def _pesu_extract_pdf_url_from_onclick(onclick):
    if not onclick:
        return ""
    match = re.search(r"['\"]([^'\"]+?\.pdf(?:\?[^'\"]*)?)['\"]", onclick, re.IGNORECASE)
    return match.group(1) if match else ""


def _pesu_collect_pdf_candidates(driver):
    candidates = []
    try:
        elements = driver.find_elements(
            By.XPATH,
            "//a|//button|//*[@role='button']|//*[@onclick]|"
            "//*[contains(translate(., 'PDF', 'pdf'), 'pdf')]"
        )
    except Exception:
        elements = []

    for element in elements:
        try:
            if not element.is_displayed():
                continue
            text = _pesu_candidate_text(element)
            href = element.get_attribute("href") or element.get_attribute("data-href") or ""
            onclick = element.get_attribute("onclick") or ""
            onclick_pdf = _pesu_extract_pdf_url_from_onclick(onclick)
            pdf_url = href if ".pdf" in href.lower() else onclick_pdf
            if pdf_url or "pdf" in text:
                candidates.append((element, pdf_url, text[:120]))
        except Exception:
            continue
    return candidates


def _pesu_filename_from_response(url, response):
    disposition = response.headers.get("content-disposition", "")
    match = re.search(r"filename\*?=(?:UTF-8''|\"?)([^\";]+)", disposition, re.IGNORECASE)
    if match:
        filename = urllib.parse.unquote(match.group(1).strip().strip('"'))
    else:
        filename = os.path.basename(urllib.parse.urlparse(url).path) or "pesu_chapter_3.pdf"

    filename = re.sub(r'[<>:"/\\|?*]+', "_", filename).strip()
    if not filename.lower().endswith(".pdf"):
        filename += ".pdf"
    return filename


def _pesu_unique_path(filename):
    path = os.path.join(PESU_DOWNLOAD_DIR, filename)
    if not os.path.exists(path):
        return path
    root, ext = os.path.splitext(filename)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(PESU_DOWNLOAD_DIR, f"{root}_{stamp}{ext}")


def _pesu_download_pdf_from_url(driver, url):
    full_url = urllib.parse.urljoin(driver.current_url, url)
    session = requests.Session()
    for cookie in driver.get_cookies():
        session.cookies.set(
            cookie.get("name"),
            cookie.get("value"),
            domain=cookie.get("domain"),
            path=cookie.get("path", "/")
        )
    response = session.get(full_url, timeout=60)
    response.raise_for_status()

    if not response.content.startswith(b"%PDF"):
        content_type = response.headers.get("content-type", "")
        if "pdf" not in content_type.lower():
            raise ValueError(f"Downloaded content does not look like a PDF: {content_type}")

    filename = _pesu_filename_from_response(full_url, response)
    path = _pesu_unique_path(filename)
    with open(path, "wb") as f:
        f.write(response.content)
    write_ui_log(f"PESU PDF downloaded: {path}")
    return path


def _pesu_wait_for_downloaded_pdf(before_files, timeout=90):
    deadline = time.time() + timeout
    while time.time() < deadline:
        current = _pesu_pdf_files()
        new_files = list(current - before_files)
        in_progress = [
            f for f in os.listdir(PESU_DOWNLOAD_DIR)
            if f.lower().endswith(".crdownload")
        ] if os.path.isdir(PESU_DOWNLOAD_DIR) else []
        if new_files and not in_progress:
            new_files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            return new_files[0]
        time.sleep(1)
    return None


def _pesu_find_embedded_pdf_url(driver):
    for selector in ["iframe", "embed", "object"]:
        try:
            for element in driver.find_elements(By.CSS_SELECTOR, selector):
                src = element.get_attribute("src") or element.get_attribute("data") or ""
                if ".pdf" in src.lower():
                    return src
        except Exception:
            continue
    return ""


def _pesu_open_or_download_first_pdf(driver):
    before = _pesu_pdf_files()
    candidates = _pesu_collect_pdf_candidates(driver)

    if not candidates:
        write_ui_log("No visible PDF candidates found on the current PESU page.")
        return None

    for element, pdf_url, label in candidates:
        write_ui_log(f"PESU PDF candidate: '{label}' url='{pdf_url}'")
        if pdf_url:
            try:
                return _pesu_download_pdf_from_url(driver, pdf_url)
            except Exception as e:
                write_ui_log(f"Direct PDF download failed, trying browser click: {e}")

        try:
            _pesu_click_element(driver, element)
        except Exception as e:
            write_ui_log(f"PDF candidate click failed: {e}")
            continue

        downloaded = _pesu_wait_for_downloaded_pdf(before, timeout=45)
        if downloaded:
            return downloaded

        try:
            for handle in driver.window_handles:
                driver.switch_to.window(handle)
                current_url = driver.current_url
                if ".pdf" in current_url.lower():
                    return _pesu_download_pdf_from_url(driver, current_url)
                embedded_url = _pesu_find_embedded_pdf_url(driver)
                if embedded_url:
                    return _pesu_download_pdf_from_url(driver, embedded_url)
        except Exception as e:
            write_ui_log(f"PDF tab inspection failed: {e}")

    return None


def _pesu_extract_pdf_text(pdf_path, max_pages=12):
    reader = PdfReader(pdf_path)
    chunks = []
    for index, page in enumerate(reader.pages[:max_pages], start=1):
        try:
            text = page.extract_text() or ""
        except Exception as e:
            write_ui_log(f"PDF page {index} extraction failed: {e}")
            text = ""
        if text.strip():
            chunks.append(f"Page {index}\n{text.strip()}")
    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(chunks)).strip()


def _pesu_basic_summary(text):
    clean = re.sub(r"\s+", " ", text).strip()
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if len(s.strip()) > 25]
    if not sentences:
        return "I extracted the PDF, but there was not enough readable text to summarize clearly."
    selected = sentences[:8]
    return "Quick extractive summary:\n- " + "\n- ".join(selected)


def _pesu_summarize_pdf_text(text, pdf_name):
    if len(text) < 80:
        return (
            "I opened the PDF, but it appears to have very little selectable text. "
            "It may be scanned images, so OCR would be needed for a reliable summary."
        )

    prompt = (
        "Summarize this PESU course material PDF for a first-year engineering "
        "student. Keep it useful for study. Include main ideas, important formulas "
        "or reactions where relevant, problem-solving steps, and likely exam points.\n\n"
        f"PDF name: {pdf_name}\n\n"
        f"Extracted text:\n{text[:14000]}"
    )
    try:
        response = ollama.chat(
            model="llama3.2:3b",
            messages=[
                {"role": "system", "content": "You are Jarvis. Be concise, accurate, and study-focused."},
                {"role": "user", "content": prompt},
            ],
        )
        return response["message"]["content"].strip()
    except Exception as e:
        write_ui_log(f"Ollama summary failed, using extractive fallback: {e}")
        return _pesu_basic_summary(text)


def _pesu_save_summary(pdf_path, summary):
    root, _ = os.path.splitext(pdf_path)
    summary_path = f"{root}_summary.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(summary.strip() + "\n")
    return summary_path


def _pesu_voice_preview(summary, limit=950):
    compact = re.sub(r"\s+", " ", summary).strip()
    if len(compact) <= limit:
        return compact
    return compact[:limit].rsplit(" ", 1)[0] + "..."


def handle_pesu_academy_command(user_command):
    request = _pesu_parse_academy_request(user_command)
    if not request["subject"]:
        ui_speak("Please include the PESU subject name, sir.")
        return

    ui_speak("Opening PESU Academy and preparing the course navigator, sir.")
    write_ui_log(
        "PESU request parsed: "
        f"sem={request['semester']}, subject='{request['subject']}', "
        f"unit={request['unit']}, resource={request['resource_kind']}, "
        f"item={request['item_index']}, summarize={request['summarize']}"
    )
    try:
        driver = _pesu_start_driver()
    except Exception as e:
        write_ui_log(f"PESU browser start error: {e}")
        ui_speak("I could not start Chrome automation for PESU Academy, sir.")
        return

    try:
        if not _pesu_login_if_needed(driver):
            return

        pdf_path, opened = _pesu_navigate_to_requested_material(driver, request)
        if not opened:
            return

        if not request["summarize"]:
            if pdf_path:
                try:
                    os.startfile(pdf_path)
                except Exception as e:
                    write_ui_log(f"Could not open downloaded PESU file locally: {e}")
            ui_speak("The requested PESU material is open, sir.")
            return

        if not pdf_path:
            ui_speak("I opened the material, but I could not find a downloadable PDF to summarize, sir.")
            return

        try:
            os.startfile(pdf_path)
        except Exception as e:
            write_ui_log(f"Could not open downloaded PDF locally: {e}")

        ui_speak("PDF opened. Extracting the text and generating the summary now, sir.")
        pdf_text = _pesu_extract_pdf_text(pdf_path)
        summary = _pesu_summarize_pdf_text(pdf_text, os.path.basename(pdf_path))
        summary_path = _pesu_save_summary(pdf_path, summary)

        write_ui_log(f"PESU chapter summary saved: {summary_path}")
        ui_speak(f"Summary ready, sir. { _pesu_voice_preview(summary) }")

        if _env_flag("PESU_CLOSE_BROWSER_AFTER_SUMMARY", False):
            driver.quit()
    except Exception as e:
        import traceback
        write_ui_log(f"PESU Academy automation error: {e}")
        write_ui_log(traceback.format_exc())
        ui_speak("The PESU Academy automation hit an error, sir. I left the browser open for inspection.")


# ====================================================================
# NEW: VOLUME CONTROL (Windows Core Audio API via pycaw)
# ====================================================================

def _get_volume_interface():
    # COM must be initialized on THIS thread before touching any pycaw/comtypes
    # object. Using comtypes' own CoInitialize (not pythoncom's) matters: pycaw
    # is built entirely on comtypes, which keeps its own internal bookkeeping of
    # COM initialization state separate from pywin32/pythoncom. Calling
    # CoInitialize() more than once on the same thread is harmless (comtypes
    # just no-ops), so it's safe to call unconditionally every time this
    # helper runs.
    CoInitialize()
    device = AudioUtilities.GetSpeakers()

    # Current pycaw releases (pip install pycaw) wrap the default output
    # device in pycaw's own AudioDevice class and expose the audio-endpoint
    # COM interface through a convenience property, .EndpointVolume, which
    # does the Activate()+cast internally. Older pycaw releases instead
    # returned the raw IMMDevice COM pointer directly, which needed the
    # manual devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    # + cast(...) dance below. Support both so this keeps working no matter
    # which pycaw version ends up installed.
    if hasattr(device, "EndpointVolume"):
        return device.EndpointVolume

    interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))


def get_current_volume():
    """Returns current system volume as an int 0-100, or None on error."""
    try:
        volume = _get_volume_interface()
        level = volume.GetMasterVolumeLevelScalar()
        return round(level * 100)
    except Exception as e:
        write_ui_log(f"Volume read error: {e}")
        return None
    finally:
        CoUninitialize()


def set_volume(percent):
    """Sets system volume to an absolute percent (0-100). Reads the level
    back after setting it and logs a warning if it didn't actually take,
    so failures surface in the log instead of silently reporting success."""
    try:
        percent = max(0, min(100, percent))
        volume = _get_volume_interface()
        volume.SetMasterVolumeLevelScalar(percent / 100, None)
        applied = round(volume.GetMasterVolumeLevelScalar() * 100)
        if abs(applied - percent) > 1:
            write_ui_log(
                f"Volume set requested {percent}% but device reports {applied}% "
                f"-- the change may not have taken effect."
            )
            return False
        return True
    except Exception as e:
        write_ui_log(f"Volume set error: {e}")
        return False
    finally:
        CoUninitialize()


def adjust_volume(delta):
    """Nudges volume up/down by delta percent. Returns new level or None."""
    current = get_current_volume()
    if current is None:
        return None
    new_level = max(0, min(100, current + delta))
    set_volume(new_level)
    return get_current_volume()


def toggle_mute():
    """Toggles mute. Returns the new mute state (True=muted), or None on error."""
    try:
        volume = _get_volume_interface()
        currently_muted = bool(volume.GetMute())
        volume.SetMute(0 if currently_muted else 1, None)
        return not currently_muted
    except Exception as e:
        write_ui_log(f"Mute toggle error: {e}")
        return None
    finally:
        CoUninitialize()


def _extract_percent_step(user_command, default=10):
    """Pulls a number out of the spoken command (e.g. 'by 20 percent'),
    falling back to a default step size if none was said."""
    match = re.search(r'(\d+)\s*(percent|%)?', user_command)
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            pass
    return default


def handle_volume_command(user_command):
    step = _extract_percent_step(user_command, default=10)

    if "mute" in user_command or "unmute" in user_command:
        is_muted = toggle_mute()
        if is_muted is None:
            ui_speak("I couldn't toggle the mute, sir.")
        else:
            ui_speak("Muted, sir." if is_muted else "Unmuted, sir.")
        return

    if any(w in user_command for w in ["what", "current", "level", "how much", "how loud"]):
        level = get_current_volume()
        if level is None:
            ui_speak("I couldn't read the current volume, sir.")
        else:
            ui_speak(f"Volume is currently at {level} percent, sir.")
        return

    # explicit "set volume to 40"
    explicit_match = re.search(r'(?:set|to)\s+(\d+)', user_command)
    if explicit_match and ("set" in user_command or "to" in user_command):
        target = int(explicit_match.group(1))
        success = set_volume(target)
        actual = get_current_volume()
        if success and actual is not None:
            ui_speak(f"Volume set to {actual} percent, sir.")
        elif actual is not None:
            ui_speak(f"I tried, sir, but the volume is actually at {actual} percent.")
        else:
            ui_speak("I couldn't confirm the volume change, sir.")
        return

    if any(w in user_command for w in ["increase", "up", "raise", "louder"]):
        new_level = adjust_volume(step)
        if new_level is not None:
            ui_speak(f"Volume increased to {new_level} percent, sir.")
        else:
            ui_speak("I couldn't adjust the volume, sir.")
        return

    if any(w in user_command for w in ["decrease", "down", "lower", "reduce", "quieter"]):
        new_level = adjust_volume(-step)
        if new_level is not None:
            ui_speak(f"Volume decreased to {new_level} percent, sir.")
        else:
            ui_speak("I couldn't adjust the volume, sir.")
        return

    ui_speak("Please tell me whether to increase, decrease, mute, or check the volume, sir.")


# ====================================================================
# NEW: BRIGHTNESS CONTROL (via screen_brightness_control / WMI)
# ====================================================================

def get_current_brightness():
    """Returns current screen brightness as an int 0-100, or None on error."""
    try:
        levels = sbc.get_brightness()
        if levels:
            return levels[0]
        return None
    except Exception as e:
        write_ui_log(f"Brightness read error: {e}")
        return None


def set_brightness(percent):
    """Sets screen brightness to an absolute percent (0-100)."""
    try:
        percent = max(0, min(100, percent))
        sbc.set_brightness(percent)
        return True
    except Exception as e:
        write_ui_log(f"Brightness set error: {e}")
        return False


def adjust_brightness(delta):
    """Nudges brightness up/down by delta percent. Returns new level or None."""
    current = get_current_brightness()
    if current is None:
        return None
    new_level = max(0, min(100, current + delta))
    set_brightness(new_level)
    return new_level


def handle_brightness_command(user_command):
    step = _extract_percent_step(user_command, default=10)

    if any(w in user_command for w in ["what", "current", "level"]):
        level = get_current_brightness()
        if level is None:
            ui_speak("I couldn't read the current brightness, sir.")
        else:
            ui_speak(f"Brightness is currently at {level} percent, sir.")
        return

    explicit_match = re.search(r'(?:set|to)\s+(\d+)', user_command)
    if explicit_match and ("set" in user_command or "to" in user_command):
        target = int(explicit_match.group(1))
        set_brightness(target)
        ui_speak(f"Brightness set to {target} percent, sir.")
        return

    if any(w in user_command for w in ["increase", "up", "raise", "brighten"]):
        new_level = adjust_brightness(step)
        if new_level is not None:
            ui_speak(f"Brightness increased to {new_level} percent, sir.")
        else:
            ui_speak("I couldn't adjust the brightness, sir.")
        return

    if any(w in user_command for w in ["decrease", "down", "lower", "dim", "reduce"]):
        new_level = adjust_brightness(-step)
        if new_level is not None:
            ui_speak(f"Brightness decreased to {new_level} percent, sir.")
        else:
            ui_speak("I couldn't adjust the brightness, sir.")
        return

    ui_speak("Please tell me whether to increase, decrease, or check the brightness, sir.")


def ask_jarvis_brain(user_input, live_context=""):
    system_prompt = (
        "You are Jarvis, the Iron Man AI assistant. Keep answers concise. "
        f"Always address the user as boss or sir. Live context: {live_context}"
    )
    try:
        response = ollama.chat(
            model='llama3.2:3b',
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user',   'content': user_input},
            ]
        )
        return response['message']['content']
    except Exception as e:
        if ui:
            ui.write_log(f"Ollama connection error: {e}")
        return "Trouble connecting to local core processors, sir."

# ====================================================================
# BACKGROUND CORE PIPELINE (FIXED HARDWARE WORKER)
# ====================================================================

def execute_command(user_command, r=None, mic_device_index=None):
    """
    Central command router. Both the local double-clap pipeline and the
    phone-bridge (see the Flask section below) call this exact function,
    so a command triggered from your phone runs through identical logic
    to one triggered by clapping at your PC -- calling, WhatsApp, opening
    files, etc. all behave the same regardless of where the text came from.

    r / mic_device_index are only needed for the "what's the message"
    follow-up prompt in the WhatsApp branch, which re-listens on the PC's
    own microphone. If called from the phone bridge without a recognizer
    (r=None), that one follow-up sub-flow is skipped gracefully.
    """
    if "goodbye" in user_command or "go to sleep" in user_command:
        ui_speak("Entering standby mode, sir.")
    elif _pesu_looks_like_academy_command(user_command):
        handle_pesu_academy_command(user_command)
    elif "call" in user_command:
        call_friend_via_phonelink(user_command)
    elif "open phone link" in user_command:
        ui_speak("Bringing up the Phone Link module, boss.")
        os.system("start ms-phone:")
    elif ("create" in user_command and
          ("whatsapp" in user_command or "send" in user_command) and
          "siddaram" in user_command):
        create_file_and_transmit_via_whatsapp(user_command)
    elif "whatsapp" in user_command or "send a message" in user_command:
        has_contact = any(c in user_command for c in CONTACTS)
        if "dont message" in user_command or not has_contact:
            ui_speak("Opening WhatsApp Web, sir.")
            webbrowser.open("https://web.whatsapp.com")
        else:
            matched = next(c for c in CONTACTS if c in user_command)
            if r is not None:
                ui_speak(f"What is the message for {matched.capitalize()}, boss?")
                time.sleep(0.5)
                msg = ui_listen(r, mic_device_index)
                if msg != "none":
                    pywhatkit.sendwhatmsg_instantly(
                        CONTACTS[matched], msg,
                        wait_time=15, tab_close=True
                    )
                    ui_speak("Message sent, sir.")
            else:
                # Remote/phone trigger with no PC mic to re-listen on --
                # ask for the message text in the same command instead.
                ui_speak(
                    f"Please include the message for {matched.capitalize()} "
                    f"in the same command, sir -- I can't re-listen remotely yet."
                )
    elif "volume" in user_command or "mute" in user_command or "unmute" in user_command:
        handle_volume_command(user_command)
    elif ("brightness" in user_command or
          "dim the screen" in user_command or
          "brighten the screen" in user_command):
        handle_brightness_command(user_command)
    elif any(app in user_command for app in APPLICATIONS):
        launch_app_by_name(user_command)
    elif any(w in user_command for w in ["open", "photo", "image"]):
        open_local_file(user_command)
    elif any(w in user_command for w in
             ["what time", "what's the time", "current time",
              "what date", "what's the date", "current date",
              "what day is it", "today's date"]):
        # FIX: date/time questions used to fall through to
        # ask_jarvis_brain, which has no real-time awareness
        # and would answer from its training data (e.g. "up
        # to December 2023") instead of the actual clock.
        # Answer directly from the system clock instead.
        now = datetime.datetime.now()
        wants_date = any(w in user_command for w in
                          ["date", "day is it", "today"])
        wants_time = any(w in user_command for w in ["time"])
        if wants_date and not wants_time:
            ui_speak(f"Today is {now.strftime('%A, %B %d, %Y')}, sir.")
        elif wants_time and not wants_date:
            ui_speak(f"It's {now.strftime('%I:%M %p')} right now, sir.")
        else:
            ui_speak(
                f"It's {now.strftime('%I:%M %p')} on "
                f"{now.strftime('%A, %B %d, %Y')}, sir."
            )
    else:
        if "battery" in user_command or "charge" in user_command:
            bat = psutil.sensors_battery()
            if bat:
                state_str = "charging" if bat.power_plugged else "discharging"
                ui_speak(f"Battery is at {bat.percent:.0f}% and is {state_str}, boss.")
        else:
            search_kw = ["won", "score", "weather", "news",
                         "latest", "today", "current"]
            ctx = ""
            if any(w in user_command for w in search_kw):
                ctx = search_the_live_web(user_command)
            ui_speak(ask_jarvis_brain(user_command, ctx))


def background_jarvis_core(r, mic_device_index):
    CHUNK, THRESHOLD = 1024, 8000
    clap_count, last_clap_time = 0, 0

    def open_clap_stream():
        audio_driver = pyaudio.PyAudio()
        audio_stream = audio_driver.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=44100,
            input=True,
            frames_per_buffer=CHUNK
        )
        return audio_driver, audio_stream

    def close_clap_stream(audio_driver, audio_stream):
        try:
            if audio_stream and audio_stream.is_active():
                audio_stream.stop_stream()
        except Exception:
            pass
        try:
            if audio_stream:
                audio_stream.close()
        except Exception:
            pass
        try:
            if audio_driver:
                audio_driver.terminate()
        except Exception:
            pass

    p, stream = open_clap_stream()

    while True:
        try:
            if stream and stream.is_stopped():
                stream.start_stream()

            raw_data = stream.read(CHUNK, exception_on_overflow=False)
            data = np.frombuffer(raw_data, dtype=np.int16)

            if np.max(np.abs(data)) > THRESHOLD:
                current_time = time.time()
                if 0.2 < current_time - last_clap_time < 1.0:
                    clap_count += 1
                else:
                    clap_count = 1
                last_clap_time = current_time

                if clap_count == 2:
                    if ui: ui.write_log("Double-clap verified. Releasing PyAudio...")

                    close_clap_stream(p, stream)
                    p, stream = None, None
                    time.sleep(0.3)

                    ui_speak("Yes sir? Systems synced.")

                    time.sleep(1.0)

                    user_command = ui_listen(r, mic_device_index)

                    if user_command != "none":
                        execute_command(user_command, r, mic_device_index)
                    else:
                        ui_speak("Sorry sir, I didn't catch that. Try again after the next double clap.")

                    clap_count = 0
                    if ui: ui.update_status("Standby", "standby")

                    time.sleep(0.5)
                    p, stream = open_clap_stream()

        except Exception as e:
            if ui: ui.write_log(f"Core error: {str(e)}")
            if stream is None:
                try:
                    p, stream = open_clap_stream()
                except Exception as reopen_error:
                    if ui: ui.write_log(f"Mic reopen error: {reopen_error}")
            time.sleep(1)

# ====================================================================
# PHONE BRIDGE -- lets your phone's browser trigger Jarvis over WiFi
# ====================================================================
# Architecture: your phone runs a webpage (served below) that listens for
# a double-clap via the Web Audio API, then uses the browser's built-in
# speech recognition to turn your voice into text and POSTs it here. This
# function runs that text through the exact same execute_command() router
# the PC clap-loop uses, then returns whatever Jarvis said so the phone
# can speak it aloud with its own text-to-speech.

PHONE_BRIDGE_PORT = 5000

def get_lan_ip():
    """Best-effort LAN IP discovery (gethostbyname often returns 127.0.0.1
    on Windows, so this opens a dummy UDP 'connection' instead, which
    forces the OS to pick the real outbound interface without sending
    any actual packets)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

phone_app = Flask(__name__)

# Minimal single-file mobile control page. Served directly so there's
# nothing extra to install on the phone -- just open the URL in Chrome.
_PHONE_PAGE_HTML = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Jarvis Remote</title>
  <style>
    body { background:#000d1a; color:#00cfff; font-family:'Courier New',monospace;
           margin:0; padding:20px; text-align:center; }
    h1 { letter-spacing:3px; font-size:22px; }
    #status { margin:20px 0; min-height:60px; font-size:15px; color:#66e0ff; }
    #talkBtn { background:#001e33; color:#00cfff; border:2px solid #00cfff;
               border-radius:50%; width:140px; height:140px; font-size:16px;
               font-family:inherit; }
    #talkBtn:active { background:#00cfff; color:#000d1a; }
    #log { text-align:left; font-size:12px; color:#0088bb; margin-top:24px;
           white-space:pre-wrap; border-top:1px solid #003a5c; padding-top:10px; }
  </style>
</head>
<body>
  <h1>J.A.R.V.I.S // REMOTE</h1>
  <div id="status">Tap the circle, or clap twice, then speak your command.</div>
  <button id="talkBtn">TAP TO TALK</button>
  <div id="log"></div>

<script>
const statusEl = document.getElementById('status');
const logEl = document.getElementById('log');
const talkBtn = document.getElementById('talkBtn');

function logLine(t) {
  const ts = new Date().toLocaleTimeString();
  logEl.textContent = `[${ts}] ${t}\\n` + logEl.textContent;
}

function speak(text, onEnd) {
  const u = new SpeechSynthesisUtterance(text);
  if (onEnd) u.onend = onEnd;
  window.speechSynthesis.speak(u);
}

async function sendCommand(text, onDone) {
  statusEl.textContent = 'Sending: "' + text + '"';
  logLine('You: ' + text);
  try {
    const res = await fetch('/command', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text: text})
    });
    const data = await res.json();
    statusEl.textContent = data.reply || 'Done.';
    logLine('Jarvis: ' + (data.reply || 'Done.'));
    speak(data.reply || 'Done.', onDone);
  } catch (e) {
    statusEl.textContent = 'Network error -- check WiFi / PC connection.';
    logLine('Error: ' + e);
    if (onDone) onDone();
  }
}

function startRecognition(onDone) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    statusEl.textContent = 'Speech recognition not supported in this browser. Use Chrome on Android.';
    if (onDone) onDone();
    return;
  }
  const rec = new SR();
  rec.lang = 'en-IN';
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  statusEl.textContent = 'Listening...';
  let handled = false;
  rec.onresult = (e) => {
    handled = true;
    const text = e.results[0][0].transcript;
    sendCommand(text, onDone);
  };
  rec.onerror = (e) => {
    handled = true;
    statusEl.textContent = 'Mic error (' + e.error + ') -- check mic permission for this site, then tap again.';
    logLine('Recognition error: ' + e.error);
    if (onDone) onDone();
  };
  // FIX: some Chrome builds silently end recognition on no-speech/timeout
  // without ever firing onerror, which left the UI frozen on "Listening..."
  // forever with zero feedback. This guarantees the user always sees
  // something and can retry.
  rec.onend = () => {
    if (!handled) {
      statusEl.textContent = 'No speech detected (or mic blocked) -- tap to try again.';
      logLine('Recognition ended with no result.');
      if (onDone) onDone();
    }
  };
  rec.start();
}

talkBtn.addEventListener('click', () => startRecognition());

// ---- Double-clap detection via Web Audio API (best-effort) ----
// Mirrors the PC script's amplitude-spike logic. Less reliable than a
// dedicated mic, so the TAP TO TALK button above is the reliable path --
// this is a bonus trigger.
let clapCount = 0, lastClapTime = 0;
const THRESHOLD = 0.35;

async function startClapListener() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({audio: true});
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const source = audioCtx.createMediaStreamSource(stream);
    const analyser = audioCtx.createAnalyser();
    analyser.fftSize = 1024;
    source.connect(analyser);
    const data = new Float32Array(analyser.fftSize);

    function poll() {
      analyser.getFloatTimeDomainData(data);
      let peak = 0;
      for (let i = 0; i < data.length; i++) peak = Math.max(peak, Math.abs(data[i]));
      if (peak > THRESHOLD) {
        const now = Date.now() / 1000;
        if (now - lastClapTime > 0.2 && now - lastClapTime < 1.0) {
          clapCount++;
        } else {
          clapCount = 1;
        }
        lastClapTime = now;
        if (clapCount === 2) {
          clapCount = 0;
          // Release this mic session before recognition grabs its own,
          // to avoid two simultaneous mic requests on some browsers.
          stream.getTracks().forEach(t => t.stop());
          // Only re-arm clap listening once Jarvis has fully finished
          // speaking (not on a blind timer) -- otherwise the phone's own
          // reply playing through its speaker could get picked up by the
          // mic and misread as another clap.
          startRecognition(startClapListener);
          return;
        }
      }
      requestAnimationFrame(poll);
    }
    poll();
  } catch (e) {
    statusEl.textContent = 'Mic permission needed for clap detection (tap button instead).';
  }
}
startClapListener();
</script>
</body>
</html>
"""

@phone_app.route("/", methods=["GET"])
def phone_page():
    return Response(_PHONE_PAGE_HTML, mimetype="text/html")

@phone_app.route("/command", methods=["POST"])
def phone_command():
    data = request.get_json(force=True, silent=True) or {}
    text = (data.get("text") or "").strip().lower()
    if not text:
        return jsonify({"reply": "I didn't receive any text, sir."}), 400

    write_ui_log(f"[Phone] User: '{text}'")

    with _reply_capture_lock:
        _reply_capture_buffer.clear()

    try:
        # No recognizer/mic_device_index passed -- phone-triggered commands
        # can't re-listen on the PC's own mic (see execute_command's
        # WhatsApp branch for how that's handled gracefully).
        execute_command(text, r=None, mic_device_index=None)
    except Exception as e:
        write_ui_log(f"[Phone] command execution error: {e}")
        return jsonify({"reply": "Something went wrong running that command, sir."}), 500

    with _reply_capture_lock:
        reply_text = " ".join(_reply_capture_buffer) if _reply_capture_buffer else "Done, sir."

    return jsonify({"reply": reply_text})

def start_phone_bridge():
    lan_ip = get_lan_ip()
    write_ui_log(
        f"Phone bridge live at https://{lan_ip}:{PHONE_BRIDGE_PORT}  "
        f"(open this in your phone's browser, same WiFi -- you'll see a "
        f"'connection not private' warning first, that's expected with a "
        f"self-signed certificate; tap Advanced -> Proceed)"
    )
    # ssl_context='adhoc' generates a throwaway self-signed certificate.
    # This is required: browsers refuse microphone/speech-recognition
    # access on plain http:// for anything other than localhost, so even
    # on your own home WiFi the bridge has to be https.
    phone_app.run(host="0.0.0.0", port=PHONE_BRIDGE_PORT, threaded=True,
                  use_reloader=False, ssl_context="adhoc")


# ====================================================================
# ENTRY POINT
# ====================================================================

if __name__ == "__main__":
    # Diagnostic mode: run `python jarvis.py --dump-phonelink` with Phone
    # Link already open to print its real control names. Use that output
    # to correct the candidate lists in call_friend_via_phonelink above.
    if len(sys.argv) > 1 and sys.argv[1] == "--dump-phonelink":
        dump_phonelink_controls()
        sys.exit(0)

    if len(sys.argv) > 1 and sys.argv[1] in {"--pesu-academy", "--pesu"}:
        handle_pesu_academy_command(
            "open pesu academy course section sem 2 mechanics statics chapter 3 first pdf summarize"
        )
        sys.exit(0)

    recognizer_instance = sr.Recognizer()

    root_window = tk.Tk()
    ui = IronManHUD(root_window)
    root_window.update()
    VOICE_MIC_DEVICE_INDEX = pick_default_input_device()

    core_worker = threading.Thread(
        target=background_jarvis_core,
        args=(recognizer_instance, VOICE_MIC_DEVICE_INDEX),
        daemon=True
    )
    core_worker.start()

    phone_bridge_worker = threading.Thread(
        target=start_phone_bridge,
        daemon=True
    )
    phone_bridge_worker.start()

    root_window.mainloop()
