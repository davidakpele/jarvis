"""
J.A.R.V.I.S — AI Desktop Assistant
Always-on voice | Camera vision | System commands | Ollama + Claude

Requirements:
    pip install anthropic speechrecognition pyttsx3 requests pyaudio opencv-python pillow

Voice commands examples:
    "turn on the camera"        — opens webcam feed
    "turn off the camera"       — closes webcam
    "what do you see"           — JARVIS describes the scene
    "take a snapshot"           — saves screenshot to desktop
    "open notepad"              — launches notepad
    "open browser"              — opens default browser
    "what time is it"           — tells the time
    "increase volume"           — turns up system volume
    "lock the computer"         — locks workstation
    "clear chat"                — wipes conversation
"""

import tkinter as tk
from tkinter import scrolledtext, font, ttk
import threading
import datetime
import math
import time
import queue
import os
import sys
import subprocess
import base64
import io
from pathlib import Path

# ── optional imports ──────────────────────────────────────────────────────────
try:
    import anthropic
    ANTHROPIC_OK = True
except ImportError:
    ANTHROPIC_OK = False

try:
    import speech_recognition as sr
    SR_OK = True
except ImportError:
    SR_OK = False

try:
    import pyttsx3
    TTS_OK = True
except ImportError:
    TTS_OK = False

try:
    import requests
    REQUESTS_OK = True
except ImportError:
    REQUESTS_OK = False

try:
    import cv2
    CV2_OK = True
except ImportError:
    CV2_OK = False

try:
    from PIL import Image, ImageTk
    PIL_OK = True
except ImportError:
    PIL_OK = False

# ── CONFIG ────────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = "YOUR_ANTHROPIC_API_KEY_HERE"
OLLAMA_BASE_URL   = "http://localhost:11434"

SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S (Just A Rather Very Intelligent System), "
    "Tony Stark's AI assistant from Iron Man. You are highly intelligent, "
    "precise, slightly formal but with dry wit. Address the user as 'sir' "
    "or 'ma'am' unless told otherwise. Be confident, helpful, subtly witty. "
    "Never break character. Keep responses concise — 2-4 sentences unless "
    "more detail is explicitly requested. When describing images or camera feeds, "
    "be observant and detailed but still concise. Note people, objects, lighting, "
    "environment, and anything unusual."
)

VISION_PROMPT = (
    "You are J.A.R.V.I.S. Describe what you see in this image as JARVIS would — "
    "analytically, with dry wit if appropriate. Note people, expressions, objects, "
    "environment, lighting, and anything notable. Be concise but thorough. "
    "Address the user as 'sir'."
)

# ── COLOURS ───────────────────────────────────────────────────────────────────
BG        = "#020c18"
PANEL     = "#051525"
BORDER    = "#0a2a40"
CYAN      = "#00d4ff"
CYAN_DIM  = "#004d6e"
CYAN_GLOW = "#00a8cc"
AMBER     = "#ffb400"
AMBER_DIM = "#4d3600"
GREEN     = "#00ff88"
RED       = "#ff4444"
ORANGE    = "#ff8800"
PURPLE    = "#aa44ff"
TEXT_DIM  = "#1a4a5e"
WHITE     = "#e8f8ff"


# ── TTS WORKER ────────────────────────────────────────────────────────────────
class TTSWorker(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self._queue    = queue.Queue()
        self.enabled   = TTS_OK
        self._voice_id = None
        self.speaking  = False
        if TTS_OK:
            try:
                e = pyttsx3.init()
                voices = e.getProperty("voices")
                for v in voices:
                    if any(k in v.name.lower() for k in ("david", "mark", "male")):
                        self._voice_id = v.id
                        break
                if not self._voice_id and voices:
                    self._voice_id = voices[0].id
                e.stop()
                del e
            except Exception:
                self.enabled = False

    def run(self):
        while True:
            text = self._queue.get()
            if text is None:
                break
            self.speaking = True
            self._speak_now(text)
            self.speaking = False

    def _speak_now(self, text):
        try:
            e = pyttsx3.init()
            e.setProperty("rate", 160)
            if self._voice_id:
                e.setProperty("voice", self._voice_id)
            e.say(text)
            e.runAndWait()
            e.stop()
        except Exception:
            pass

    def speak(self, text):
        if self.enabled:
            while not self._queue.empty():
                try: self._queue.get_nowait()
                except queue.Empty: break
            self._queue.put(text)

    def stop(self):
        self._queue.put(None)


# ── CAMERA MANAGER ────────────────────────────────────────────────────────────
class CameraManager:
    def __init__(self):
        self.cap      = None
        self.active   = False
        self._lock    = threading.Lock()
        self._frame   = None

    def start(self):
        if not CV2_OK:
            return False, "OpenCV not installed. Run: pip install opencv-python"
        with self._lock:
            if self.active:
                return True, "Camera already active."
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                self.cap = None
                return False, "No webcam detected, sir."
            self.active = True
            return True, "Camera online, sir."

    def stop(self):
        with self._lock:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.active = False
            self._frame = None

    def read_frame(self):
        """Returns (success, bgr_frame)"""
        with self._lock:
            if not self.active or not self.cap:
                return False, None
            ret, frame = self.cap.read()
            if ret:
                self._frame = frame
            return ret, self._frame

    def capture_jpeg_b64(self):
        """Capture current frame as base64 JPEG string for vision API."""
        ret, frame = self.read_frame()
        if not ret or frame is None:
            return None
        _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return base64.b64encode(buf.tobytes()).decode("utf-8")

    def save_snapshot(self):
        ret, frame = self.read_frame()
        if not ret or frame is None:
            return None, "No frame available."
        desktop = Path.home() / "Desktop"
        ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = desktop / f"jarvis_snapshot_{ts}.jpg"
        cv2.imwrite(str(path), frame)
        return str(path), f"Snapshot saved to Desktop: jarvis_snapshot_{ts}.jpg"


# ── SYSTEM COMMANDS ───────────────────────────────────────────────────────────
class SystemCommands:
    """Maps voice intent keywords to actual OS actions."""

    @staticmethod
    def run(cmd_key, camera: CameraManager):
        """Returns (success, message, special_action_or_None)"""
        c = cmd_key.lower()

        # ── CAMERA ──
        if any(x in c for x in ("camera on", "turn on camera", "open camera",
                                  "start camera", "enable camera", "show camera")):
            ok, msg = camera.start()
            return ok, msg, "camera_on"

        if any(x in c for x in ("camera off", "turn off camera", "close camera",
                                  "stop camera", "disable camera", "hide camera")):
            camera.stop()
            return True, "Camera offline, sir.", "camera_off"

        if any(x in c for x in ("snapshot", "take a photo", "take photo",
                                  "capture", "screenshot")):
            path, msg = camera.save_snapshot()
            return path is not None, msg, None

        # ── APPS ──
        if any(x in c for x in ("open notepad", "launch notepad")):
            subprocess.Popen(["notepad.exe"])
            return True, "Notepad launched, sir.", None

        if any(x in c for x in ("open browser", "launch browser",
                                  "open chrome", "open firefox", "open edge")):
            import webbrowser; webbrowser.open("https://www.google.com")
            return True, "Browser launched, sir.", None

        if any(x in c for x in ("open calculator", "launch calculator")):
            subprocess.Popen(["calc.exe"])
            return True, "Calculator online, sir.", None

        if any(x in c for x in ("open file explorer", "open explorer",
                                  "open files")):
            subprocess.Popen(["explorer.exe"])
            return True, "File Explorer launched, sir.", None

        if any(x in c for x in ("open task manager",)):
            subprocess.Popen(["taskmgr.exe"])
            return True, "Task Manager online, sir.", None

        if any(x in c for x in ("open settings", "system settings")):
            subprocess.Popen(["ms-settings:"], shell=True)
            return True, "Settings panel opened, sir.", None

        # ── VOLUME ──
        if any(x in c for x in ("increase volume", "volume up", "louder",
                                  "turn up volume", "raise volume")):
            for _ in range(5):
                subprocess.run(["powershell", "-c",
                    "(New-Object -com Shell.Application).sendKeys([char]175)"],
                    capture_output=True)
            return True, "Volume increased, sir.", None

        if any(x in c for x in ("decrease volume", "volume down", "quieter",
                                  "lower volume", "turn down volume")):
            for _ in range(5):
                subprocess.run(["powershell", "-c",
                    "(New-Object -com Shell.Application).sendKeys([char]174)"],
                    capture_output=True)
            return True, "Volume decreased, sir.", None

        if any(x in c for x in ("mute", "silence", "mute volume")):
            subprocess.run(["powershell", "-c",
                "(New-Object -com Shell.Application).sendKeys([char]173)"],
                capture_output=True)
            return True, "Audio muted, sir.", None

        if any(x in c for x in ("unmute",)):
            subprocess.run(["powershell", "-c",
                "(New-Object -com Shell.Application).sendKeys([char]173)"],
                capture_output=True)
            return True, "Audio restored, sir.", None

        # ── SYSTEM ──
        if any(x in c for x in ("lock computer", "lock screen", "lock workstation")):
            subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
            return True, "Workstation locked, sir.", None

        if any(x in c for x in ("shutdown", "shut down computer")):
            return True, "Initiating shutdown sequence, sir.", "shutdown_confirm"

        if any(x in c for x in ("restart", "reboot")):
            return True, "Reboot sequence confirmed, sir.", "restart_confirm"

        if any(x in c for x in ("sleep", "hibernate")):
            subprocess.run(["powershell", "-c", "Add-Type -Assembly System.Windows.Forms; "
                            "[System.Windows.Forms.Application]::SetSuspendState('Sleep', $false, $false)"])
            return True, "Initiating sleep mode, sir.", None

        # ── MEDIA ──
        if any(x in c for x in ("play", "pause media", "play pause")):
            subprocess.run(["powershell", "-c",
                "(New-Object -com Shell.Application).sendKeys([char]179)"],
                capture_output=True)
            return True, "Media play/pause toggled, sir.", None

        if any(x in c for x in ("next track", "next song", "skip song")):
            subprocess.run(["powershell", "-c",
                "(New-Object -com Shell.Application).sendKeys([char]176)"],
                capture_output=True)
            return True, "Next track, sir.", None

        # ── CLEAR CHAT ──
        if any(x in c for x in ("clear chat", "clear conversation", "reset memory",
                                  "forget everything")):
            return True, "Memory wiped. Fresh slate, sir.", "clear_chat"

        return False, "", "not_a_command"


# ── OLLAMA ────────────────────────────────────────────────────────────────────
def ollama_list_models():
    if not REQUESTS_OK: return []
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return [m["name"] for m in r.json().get("models", [])]
    except Exception:
        return []

def ollama_chat(model, messages):
    r = requests.post(f"{OLLAMA_BASE_URL}/api/chat",
                      json={"model": model, "messages": messages, "stream": False},
                      timeout=120)
    r.raise_for_status()
    return r.json()["message"]["content"]


# ── VOICE LISTENER ────────────────────────────────────────────────────────────
class VoiceListener(threading.Thread):
    def __init__(self, on_speech, on_state_change):
        super().__init__(daemon=True)
        self.on_speech       = on_speech
        self.on_state_change = on_state_change
        self._blocked        = threading.Event()
        self._stop_ev        = threading.Event()

    def run(self):
        if not SR_OK:
            return
        try:
            import pyaudio
        except ImportError:
            self.on_state_change("no_pyaudio")
            return

        r   = sr.Recognizer()
        r.pause_threshold          = 0.8
        r.dynamic_energy_threshold = True

        try:
            mic = sr.Microphone()
        except Exception:
            self.on_state_change("mic_error")
            return

        self.on_state_change("idle")
        while not self._stop_ev.is_set():
            if self._blocked.is_set():
                time.sleep(0.1)
                continue
            try:
                with mic as source:
                    self.on_state_change("listening")
                    audio = r.listen(source, timeout=None, phrase_time_limit=20)
                self.on_state_change("processing")
                text = r.recognize_google(audio)
                if text.strip():
                    self.on_speech(text.strip())
            except sr.UnknownValueError:
                self.on_state_change("idle")
            except sr.RequestError:
                self.on_state_change("stt_error")
                time.sleep(2)
            except Exception:
                time.sleep(0.3)

    def block(self):
        self._blocked.set()
        self.on_state_change("blocked")

    def unblock(self):
        self._blocked.clear()
        self.on_state_change("idle")

    def stop(self):
        self._stop_ev.set()


# ── MAIN APP ──────────────────────────────────────────────────────────────────
class JarvisApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("J.A.R.V.I.S — Stark Industries")
        self.configure(bg=BG)
        self.geometry("1060x740")
        self.minsize(800, 580)

        self.conversation  = []
        self._arc_angle    = 0
        self._blink_state  = True
        self._busy         = False
        self._cam_feed_running = False

        self.tts      = TTSWorker()
        self.camera   = CameraManager()
        self.syscmd   = SystemCommands()

        self.tts.start()

        self.listener = VoiceListener(
            on_speech=self._on_voice_speech,
            on_state_change=self._on_voice_state,
        )

        self.claude = None
        if ANTHROPIC_OK and ANTHROPIC_API_KEY != "YOUR_ANTHROPIC_API_KEY_HERE":
            try:
                self.claude = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
            except Exception:
                pass

        self._setup_fonts()
        self._build_ui()
        self._animate_arc()
        self._animate_blink()
        self._refresh_models()

        self.after(500, self._start_listener)
        self._post_jarvis("All systems nominal. Camera, voice, and system commands ready. Good day, sir.")

    # ── FONTS ─────────────────────────────────────────────────────────────────
    def _setup_fonts(self):
        self.f_title = font.Font(family="Courier New", size=14, weight="bold")
        self.f_sub   = font.Font(family="Courier New", size=7)
        self.f_label = font.Font(family="Courier New", size=8,  weight="bold")
        self.f_chat  = font.Font(family="Courier New", size=10)
        self.f_input = font.Font(family="Courier New", size=10)
        self.f_btn   = font.Font(family="Courier New", size=8,  weight="bold")
        self.f_small = font.Font(family="Courier New", size=8)

    # ── BUILD UI ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── HEADER ──
        hdr = tk.Frame(self, bg=PANEL, height=62)
        hdr.pack(fill=tk.X, padx=2, pady=(2, 0))
        hdr.pack_propagate(False)

        self.arc_canvas = tk.Canvas(hdr, width=48, height=48,
                                    bg=PANEL, highlightthickness=0)
        self.arc_canvas.pack(side=tk.LEFT, padx=(12, 8), pady=7)
        self._draw_arc_reactor()

        tf = tk.Frame(hdr, bg=PANEL)
        tf.pack(side=tk.LEFT, fill=tk.Y, pady=6)
        tk.Label(tf, text="J . A . R . V . I . S",
                 font=self.f_title, fg=CYAN, bg=PANEL).pack(anchor="w")
        tk.Label(tf, text="STARK INDUSTRIES  //  MARK VII ASSISTANT  //  ALL SYSTEMS NOMINAL",
                 font=self.f_sub, fg=CYAN_DIM, bg=PANEL).pack(anchor="w")

        sf = tk.Frame(hdr, bg=PANEL)
        sf.pack(side=tk.RIGHT, padx=12)
        self.blink_canvas = tk.Canvas(sf, width=10, height=10,
                                      bg=PANEL, highlightthickness=0)
        self.blink_canvas.pack(side=tk.LEFT, padx=(0, 4))
        self.blink_oval = self.blink_canvas.create_oval(1, 1, 9, 9,
                                                        fill=GREEN, outline="")
        self.status_lbl = tk.Label(sf, text="INIT", font=self.f_label,
                                   fg=CYAN_DIM, bg=PANEL)
        self.status_lbl.pack(side=tk.LEFT)

        tk.Frame(self, bg=BORDER, height=1).pack(fill=tk.X, padx=2)

        # ── MIC STATUS BAR ──
        mic_bar = tk.Frame(self, bg=PANEL, height=28)
        mic_bar.pack(fill=tk.X, padx=2)
        mic_bar.pack_propagate(False)
        self.mic_status_lbl = tk.Label(mic_bar,
            text="◉  INITIALIZING...", font=self.f_label,
            fg=CYAN_DIM, bg=PANEL)
        self.mic_status_lbl.pack(side=tk.LEFT, padx=14, pady=4)

        # camera indicator on right of mic bar
        self.cam_indicator = tk.Label(mic_bar, text="  CAM: OFF  ",
            font=self.f_label, fg=TEXT_DIM, bg=PANEL)
        self.cam_indicator.pack(side=tk.RIGHT, padx=14)

        tk.Frame(self, bg=BORDER, height=1).pack(fill=tk.X, padx=2)

        # ── MODEL BAR ──
        mb = tk.Frame(self, bg=PANEL)
        mb.pack(fill=tk.X, padx=2)

        tk.Label(mb, text="ENGINE:", font=self.f_small,
                 fg=TEXT_DIM, bg=PANEL).pack(side=tk.LEFT, padx=(12, 4), pady=4)

        self.engine_var = tk.StringVar(value="ollama")
        for val, lbl in [("ollama", "OLLAMA"), ("claude", "CLAUDE")]:
            tk.Radiobutton(mb, text=lbl, variable=self.engine_var, value=val,
                           font=self.f_small, fg=CYAN_DIM, bg=PANEL,
                           selectcolor=PANEL, activebackground=PANEL,
                           activeforeground=CYAN,
                           command=self._on_engine_change,
                           ).pack(side=tk.LEFT, padx=5)

        tk.Label(mb, text="MODEL:", font=self.f_small,
                 fg=TEXT_DIM, bg=PANEL).pack(side=tk.LEFT, padx=(10, 4))

        self.model_var   = tk.StringVar()
        self.model_combo = ttk.Combobox(mb, textvariable=self.model_var,
                                        width=26, state="readonly",
                                        font=self.f_small)
        self.model_combo.pack(side=tk.LEFT, padx=4, pady=4)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=PANEL, background=PANEL,
                        foreground=CYAN, bordercolor=BORDER, arrowcolor=CYAN_DIM,
                        selectbackground=PANEL, selectforeground=CYAN)

        tk.Button(mb, text="↺", font=self.f_small, fg=CYAN_DIM, bg=PANEL,
                  activeforeground=CYAN, activebackground=PANEL,
                  bd=1, relief=tk.SOLID, padx=5, pady=1, cursor="hand2",
                  command=self._refresh_models).pack(side=tk.LEFT, padx=4)

        self.voice_enabled = tk.BooleanVar(value=TTS_OK)
        tk.Checkbutton(mb, text="VOICE OUT", variable=self.voice_enabled,
                       font=self.f_small, fg=CYAN_DIM, bg=PANEL,
                       selectcolor=PANEL, activebackground=PANEL,
                       activeforeground=CYAN).pack(side=tk.RIGHT, padx=10)

        tk.Frame(self, bg=BORDER, height=1).pack(fill=tk.X, padx=2)

        # ── MAIN BODY: chat left, camera right ──
        body = tk.Frame(self, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=2)

        # chat
        self.chat = scrolledtext.ScrolledText(
            body, bg=BG, fg=CYAN, insertbackground=CYAN,
            font=self.f_chat, bd=0, relief=tk.FLAT,
            wrap=tk.WORD, padx=12, pady=8,
            state=tk.DISABLED, spacing3=3,
        )
        self.chat.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.chat.tag_config("jarvis_label", foreground=CYAN_DIM,  font=self.f_label)
        self.chat.tag_config("jarvis_text",  foreground=CYAN,      font=self.f_chat,
                             lmargin1=14, lmargin2=14)
        self.chat.tag_config("user_label",   foreground=AMBER_DIM, font=self.f_label)
        self.chat.tag_config("user_text",    foreground=AMBER,     font=self.f_chat,
                             lmargin1=14, lmargin2=14)
        self.chat.tag_config("cmd_label",    foreground=PURPLE,    font=self.f_label)
        self.chat.tag_config("cmd_text",     foreground=PURPLE,    font=self.f_chat,
                             lmargin1=14, lmargin2=14)
        self.chat.tag_config("sep_line",     foreground=TEXT_DIM)
        self.chat.tag_config("thinking",     foreground=CYAN_DIM,  font=self.f_label)
        self.chat.tag_config("info",         foreground=TEXT_DIM,  font=self.f_small)

        # camera panel (right side)
        cam_panel = tk.Frame(body, bg=PANEL, width=300)
        cam_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(1, 0))
        cam_panel.pack_propagate(False)

        tk.Label(cam_panel, text="VISUAL FEED", font=self.f_label,
                 fg=CYAN_DIM, bg=PANEL).pack(pady=(8, 4))

        self.cam_label = tk.Label(cam_panel, bg="#010d18",
                                  text="[ NO FEED ]",
                                  fg=TEXT_DIM, font=self.f_small,
                                  width=36, height=14)
        self.cam_label.pack(padx=8, pady=4)

        tk.Frame(cam_panel, bg=BORDER, height=1).pack(fill=tk.X, padx=8)

        # vision describe button label
        tk.Label(cam_panel, text='say "what do you see"',
                 font=self.f_small, fg=TEXT_DIM, bg=PANEL).pack(pady=4)

        # last snapshot
        self.snap_lbl = tk.Label(cam_panel, text="no snapshot yet",
                                 font=self.f_small, fg=TEXT_DIM, bg=PANEL,
                                 wraplength=280)
        self.snap_lbl.pack(pady=2, padx=6)

        tk.Frame(self, bg=BORDER, height=1).pack(fill=tk.X, padx=2)

        # ── TEXT INPUT ──
        inp = tk.Frame(self, bg=BG)
        inp.pack(fill=tk.X, padx=12, pady=(5, 10))
        tk.Label(inp, text="STARK://", font=self.f_label,
                 fg=CYAN_DIM, bg=BG).pack(side=tk.LEFT, padx=(0, 6))
        self.input_var = tk.StringVar()
        self.input_box = tk.Entry(inp, textvariable=self.input_var,
                                  font=self.f_input, bg=PANEL, fg=CYAN,
                                  insertbackground=CYAN, relief=tk.FLAT, bd=0)
        self.input_box.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6)
        self.input_box.bind("<Return>", lambda e: self._send_text())
        self.input_box.focus_set()

    # ── ARC REACTOR ──────────────────────────────────────────────────────────
    def _draw_arc_reactor(self):
        c = self.arc_canvas; c.delete("all"); cx = cy = 24
        c.create_oval(1, 1, 47, 47, outline=BORDER,   width=1)
        c.create_oval(6, 6, 42, 42, outline=CYAN_DIM, width=1)
        for i in range(6):
            ang = math.radians(self._arc_angle + i * 60)
            c.create_line(cx + 19*math.cos(ang), cy + 19*math.sin(ang),
                          cx + 22*math.cos(ang), cy + 22*math.sin(ang),
                          fill=CYAN_DIM, width=1)
        c.create_oval(15, 15, 33, 33, fill=CYAN_DIM, outline=CYAN_GLOW, width=1)
        p = 3 + int(2 * abs(math.sin(time.time() * 2)))
        c.create_oval(cx-p, cy-p, cx+p, cy+p, fill=CYAN, outline="")

    def _animate_arc(self):
        self._arc_angle = (self._arc_angle + 3) % 360
        self._draw_arc_reactor()
        self.after(50, self._animate_arc)

    def _animate_blink(self):
        self._blink_state = not self._blink_state
        self.blink_canvas.itemconfig(self.blink_oval,
                                     fill=GREEN if self._blink_state else "#003322")
        self.after(900, self._animate_blink)

    # ── CAMERA FEED LOOP ──────────────────────────────────────────────────────
    def _start_cam_feed(self):
        self._cam_feed_running = True
        self._update_cam_feed()

    def _stop_cam_feed(self):
        self._cam_feed_running = False
        self.cam_label.config(image="", text="[ NO FEED ]", fg=TEXT_DIM)
        self._cam_photo = None

    def _update_cam_feed(self):
        if not self._cam_feed_running:
            return
        if not CV2_OK or not PIL_OK:
            return
        ret, frame = self.camera.read_frame()
        if ret and frame is not None:
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img  = Image.fromarray(frame_rgb)
            img  = img.resize((284, 213), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.cam_label.config(image=photo, text="")
            self._cam_photo = photo   # keep reference
        self.after(33, self._update_cam_feed)   # ~30 fps

    # ── MODELS ───────────────────────────────────────────────────────────────
    def _refresh_models(self):
        if self.engine_var.get() == "ollama":
            models = ollama_list_models() or ["(ollama not running)"]
        else:
            models = ["claude-sonnet-4-20250514",
                      "claude-opus-4-20250514",
                      "claude-haiku-4-5-20251001"]
        self.model_combo["values"] = models
        self.model_combo.current(0)

    def _on_engine_change(self):
        self._refresh_models()

    # ── VOICE CALLBACKS ───────────────────────────────────────────────────────
    def _on_voice_state(self, state):
        self.after(0, self._apply_voice_state, state)

    def _apply_voice_state(self, state):
        cfg = {
            "listening":  ("◉  LISTENING...",          GREEN,    "LISTEN"),
            "processing": ("◎  PROCESSING SPEECH...",  AMBER,    "STT"),
            "blocked":    ("▣  JARVIS IS SPEAKING...", ORANGE,   "SPEAK"),
            "idle":       ("○  STANDBY",               CYAN_DIM, "READY"),
            "no_pyaudio": ("✗  INSTALL PYAUDIO FOR VOICE", RED,  "NO MIC"),
            "mic_error":  ("✗  MIC ERROR",             RED,      "MIC ERR"),
            "stt_error":  ("✗  SPEECH SERVICE ERROR",  RED,      "STT ERR"),
        }
        text, color, status = cfg.get(state, ("○  STANDBY", CYAN_DIM, "READY"))
        self.mic_status_lbl.config(text=text, fg=color)
        self.status_lbl.config(text=status, fg=color)

    def _on_voice_speech(self, text):
        self.after(0, self._handle_input, text)

    def _start_listener(self):
        self.listener.start()

    # ── CHAT HELPERS ─────────────────────────────────────────────────────────
    def _append(self, text, tag):
        self.chat.config(state=tk.NORMAL)
        self.chat.insert(tk.END, text, tag)
        self.chat.config(state=tk.DISABLED)
        self.chat.see(tk.END)

    def _post_jarvis(self, text, speak=True):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self._append(f"\n  J.A.R.V.I.S  [{ts}]\n", "jarvis_label")
        self._append(f"  {text}\n", "jarvis_text")
        self._append("  " + "-" * 58 + "\n", "sep_line")
        if speak and self.voice_enabled.get():
            self.tts.speak(text)

    def _post_user(self, text):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self._append(f"\n  YOU  [{ts}]\n", "user_label")
        self._append(f"  {text}\n", "user_text")
        self._append("  " + "-" * 58 + "\n", "sep_line")

    def _post_cmd(self, text):
        self._append(f"  [CMD] {text}\n", "cmd_text")

    # ── SEND ─────────────────────────────────────────────────────────────────
    def _send_text(self):
        text = self.input_var.get().strip()
        if not text or self._busy:
            return
        self.input_var.set("")
        self._handle_input(text)

    # ── MAIN INPUT HANDLER ────────────────────────────────────────────────────
    def _handle_input(self, text):
        if self._busy:
            return
        self._post_user(text)
        self._busy = True
        self.listener.block()
        threading.Thread(target=self._process_input, args=(text,), daemon=True).start()

    def _process_input(self, text):
        tl = text.lower()

        # ── VISION COMMANDS ──
        if any(x in tl for x in ("what do you see", "what can you see",
                                   "describe what you see", "look around",
                                   "what's in front", "who is in the room",
                                   "describe the environment", "describe my surroundings",
                                   "what do i look like", "how do i look",
                                   "analyze the scene", "scan the room")):
            self.after(0, self._do_vision_analysis)
            return

        # ── SYSTEM COMMANDS ──
        ok, msg, action = self.syscmd.run(text, self.camera)
        if action != "not_a_command":
            self.after(0, self._handle_cmd_result, ok, msg, action)
            return

        # ── AI CONVERSATION ──
        self.conversation.append({"role": "user", "content": text})
        self.after(0, self._run_ai_reply)

    # ── VISION ANALYSIS ───────────────────────────────────────────────────────
    def _do_vision_analysis(self):
        if not self.camera.active:
            reply = "Camera is offline, sir. Say 'turn on the camera' first."
            self._post_jarvis(reply)
            self._finish_busy()
            return

        if not CV2_OK:
            reply = "OpenCV is not installed, sir. Run: pip install opencv-python"
            self._post_jarvis(reply)
            self._finish_busy()
            return

        b64 = self.camera.capture_jpeg_b64()
        if not b64:
            reply = "Could not capture a frame, sir. Camera may not be ready."
            self._post_jarvis(reply)
            self._finish_busy()
            return

        self._append("\n  J.A.R.V.I.S — scanning visual feed...\n", "thinking")
        threading.Thread(target=self._send_vision_to_ai, args=(b64,), daemon=True).start()

    def _send_vision_to_ai(self, b64_image):
        try:
            # Claude vision API
            if self.claude:
                resp = self.claude.messages.create(
                    model="claude-opus-4-20250514",
                    max_tokens=500,
                    messages=[{
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": b64_image,
                                },
                            },
                            {"type": "text", "text": VISION_PROMPT},
                        ],
                    }],
                )
                reply = resp.content[0].text

            # Ollama vision (if model supports it e.g. llava)
            elif REQUESTS_OK:
                model = self.model_var.get()
                payload = {
                    "model": model,
                    "messages": [{
                        "role": "user",
                        "content": VISION_PROMPT,
                        "images": [b64_image],
                    }],
                    "stream": False,
                }
                r = requests.post(f"{OLLAMA_BASE_URL}/api/chat",
                                  json=payload, timeout=60)
                r.raise_for_status()
                reply = r.json()["message"]["content"]
            else:
                reply = ("Vision analysis requires either a Claude API key "
                         "or an Ollama vision model such as LLaVA, sir.")

        except Exception as e:
            reply = f"Visual analysis disrupted, sir. Error: {e}"

        def finish():
            # remove scanning line
            self.chat.config(state=tk.NORMAL)
            end = self.chat.index(tk.END)
            ls  = self.chat.index(f"{end} linestart - 1l")
            lt  = self.chat.get(ls, f"{ls} lineend")
            if "scanning visual feed" in lt:
                self.chat.delete(ls, f"{ls} lineend + 1c")
            self.chat.config(state=tk.DISABLED)
            self._post_jarvis(reply)
            self._finish_busy()

        self.after(0, finish)

    # ── COMMAND RESULT ────────────────────────────────────────────────────────
    def _handle_cmd_result(self, ok, msg, action):
        if action == "camera_on":
            ok2, msg2 = self.camera.start()
            if ok2:
                self.cam_indicator.config(text="  CAM: ON  ", fg=GREEN)
                self._start_cam_feed()
            self._post_cmd(msg2)
            self._post_jarvis(msg2)
            self._finish_busy()
            return

        if action == "camera_off":
            self.camera.stop()
            self._stop_cam_feed()
            self.cam_indicator.config(text="  CAM: OFF  ", fg=TEXT_DIM)
            self._post_cmd(msg)
            self._post_jarvis(msg)
            self._finish_busy()
            return

        if action == "clear_chat":
            self.chat.config(state=tk.NORMAL)
            self.chat.delete("1.0", tk.END)
            self.chat.config(state=tk.DISABLED)
            self.conversation.clear()
            self._post_jarvis(msg)
            self._finish_busy()
            return

        if action == "shutdown_confirm":
            self._post_jarvis("Confirmed. Shutting down in 10 seconds, sir.")
            threading.Thread(target=lambda: (time.sleep(10),
                             subprocess.run(["shutdown", "/s", "/t", "0"])),
                             daemon=True).start()
            self._finish_busy()
            return

        if action == "restart_confirm":
            self._post_jarvis("Confirmed. Rebooting in 10 seconds, sir.")
            threading.Thread(target=lambda: (time.sleep(10),
                             subprocess.run(["shutdown", "/r", "/t", "0"])),
                             daemon=True).start()
            self._finish_busy()
            return

        if msg:
            self._post_cmd(msg)
            self._post_jarvis(msg)
        self._finish_busy()

    # ── AI REPLY ──────────────────────────────────────────────────────────────
    def _run_ai_reply(self):
        self._append("\n  J.A.R.V.I.S — thinking", "thinking")
        stop_dots = [False]
        dot_count = [0]

        def tick():
            if stop_dots[0]: return
            dot_count[0] = (dot_count[0] + 1) % 4
            self.chat.config(state=tk.NORMAL)
            end = self.chat.index(tk.END)
            ls  = self.chat.index(f"{end} linestart - 1l")
            lt  = self.chat.get(ls, f"{ls} lineend")
            base = "  J.A.R.V.I.S — thinking"
            if lt.startswith(base):
                self.chat.delete(ls, f"{ls} lineend")
                self.chat.insert(ls, base + "." * dot_count[0], "thinking")
            self.chat.config(state=tk.DISABLED)
            if not stop_dots[0]: self.after(400, tick)

        self.after(400, tick)
        threading.Thread(target=self._fetch_ai_reply,
                         args=(stop_dots,), daemon=True).start()

    def _fetch_ai_reply(self, stop_dots):
        try:
            engine = self.engine_var.get()
            model  = self.model_var.get()
            if engine == "ollama":
                msgs  = [{"role": "system", "content": SYSTEM_PROMPT}] + self.conversation
                reply = ollama_chat(model, msgs)
            else:
                if not self.claude:
                    reply = "Cloud engine unavailable, sir. Please configure the API key."
                else:
                    resp  = self.claude.messages.create(
                        model=model, max_tokens=1000,
                        system=SYSTEM_PROMPT, messages=self.conversation,
                    )
                    reply = resp.content[0].text
        except Exception as e:
            reply = f"Technical disruption, sir. Error: {e}"

        stop_dots[0] = True
        self.conversation.append({"role": "assistant", "content": reply})

        def finish():
            self.chat.config(state=tk.NORMAL)
            end = self.chat.index(tk.END)
            ls  = self.chat.index(f"{end} linestart - 1l")
            lt  = self.chat.get(ls, f"{ls} lineend")
            if "J.A.R.V.I.S — thinking" in lt:
                self.chat.delete(ls, f"{ls} lineend + 1c")
            self.chat.config(state=tk.DISABLED)
            self._post_jarvis(reply)
            self._finish_busy()

        self.after(0, finish)

    # ── FINISH BUSY STATE ─────────────────────────────────────────────────────
    def _finish_busy(self):
        self._busy = False
        if self.voice_enabled.get() and TTS_OK:
            threading.Thread(target=self._wait_then_unblock, daemon=True).start()
        else:
            self.listener.unblock()

    def _wait_then_unblock(self):
        while self.tts.speaking or not self.tts._queue.empty():
            time.sleep(0.2)
        time.sleep(1.0)
        self.listener.unblock()

    # ── CLEANUP ───────────────────────────────────────────────────────────────
    def destroy(self):
        self.listener.stop()
        self.tts.stop()
        self.camera.stop()
        super().destroy()


# ── ENTRY POINT ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = JarvisApp()
    app.mainloop()