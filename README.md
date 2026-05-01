# J.A.R.V.I.S — AI Desktop Assistant

> *"Just A Rather Very Intelligent System"*
> Inspired by Tony Stark's AI from Iron Man — built in Python.

A fully voice-driven, always-listening AI desktop assistant with live camera vision, system command execution, and support for both local (Ollama) and cloud (Claude) AI engines. No clicking required — just speak.

---

## Table of Contents

1. [Features Overview](#features-overview)
2. [Requirements](#requirements)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Running the App](#running-the-app)
6. [Voice Commands Reference](#voice-commands-reference)
7. [Camera & Vision System](#camera--vision-system)
8. [AI Engines](#ai-engines)
9. [UI Layout](#ui-layout)
10. [Architecture & Code Structure](#architecture--code-structure)
11. [Threading Model](#threading-model)
12. [Known Issues & Fixes Applied](#known-issues--fixes-applied)
13. [Troubleshooting](#troubleshooting)
14. [Extending JARVIS](#extending-jarvis)
15. [File Structure](#file-structure)

---

## Features Overview

| Feature | Description |
|---|---|
| **Always-on voice** | Microphone runs in a permanent background loop — no button press needed |
| **Text-to-speech** | Every JARVIS reply is spoken aloud using your system's TTS engine |
| **Live camera feed** | Webcam stream displayed in real time inside the app |
| **AI vision** | JARVIS analyzes your webcam frame and describes what it sees |
| **System commands** | Control your PC by voice — apps, volume, lock, shutdown, sleep, media |
| **Snapshots** | Save a timestamped photo to your Desktop on command |
| **Ollama (local AI)** | Run any locally installed Ollama model — fully offline |
| **Claude (cloud AI)** | Use Anthropic's Claude models for higher-quality responses and vision |
| **Multi-engine switch** | Toggle between Ollama and Claude at runtime from the UI |
| **Conversation memory** | Full chat history passed to the AI each turn for context |
| **HUD-style UI** | Dark Stark Industries themed interface with animated arc reactor |
| **Text input fallback** | Type commands if microphone is unavailable |
| **Graceful degradation** | Each optional library is wrapped — app runs even if some aren't installed |

---

## Requirements

### Python
- Python **3.9 or higher** (tested on 3.11)
- Windows 10/11 (primary target — some system commands are Windows-only)

### Python Packages

| Package | Purpose | Required? |
|---|---|---|
| `anthropic` | Claude cloud AI + vision API | Optional (for Claude engine) |
| `speechrecognition` | Converts microphone audio to text | Optional (for voice input) |
| `pyaudio` | Microphone hardware access | Optional (required by speechrecognition) |
| `pyttsx3` | Text-to-speech (speaks JARVIS replies) | Optional (for voice output) |
| `requests` | Communicates with Ollama API | Optional (for Ollama engine) |
| `opencv-python` | Webcam capture and frame processing | Optional (for camera features) |
| `pillow` | Converts OpenCV frames to tkinter images | Optional (for camera display) |
| `tkinter` | Desktop GUI framework | **Built into Python** |

> **Note:** The app starts and runs even if optional packages are missing. Missing features are gracefully disabled with an informational message.

---

## Installation

### Step 1 — Clone or download the project

```
jarvis/
  main.py        ← the application
  README.md      ← this file
```

### Step 2 — Create a virtual environment

```bash
python -m venv jarvis-env
```

Activate it:

```bash
# Windows (Git Bash / PowerShell)
jarvis-env\Scripts\activate

# macOS / Linux
source jarvis-env/bin/activate
```

You will see `(jarvis-env)` in your terminal prompt when active.

### Step 3 — Install dependencies

**All features:**
```bash
pip install anthropic speechrecognition pyttsx3 requests opencv-python pillow
```

**Voice input only (no camera):**
```bash
pip install speechrecognition pyttsx3 requests
```

**Minimum (text only, Ollama only):**
```bash
pip install requests
```

### Step 4 — Install PyAudio (Windows)

PyAudio requires a special install on Windows. Try in order:

```bash
# Option 1 — direct (works on most systems now)
pip install pyaudio

# Option 2 — trusted host flag if you get SSL errors
pip install pyaudio --trusted-host pypi.org --trusted-host files.pythonhosted.org
```

If both fail, download the prebuilt wheel manually:
1. Go to: `https://pypi.org/project/PyAudio/#files`
2. Download `PyAudio-0.2.14-cp311-cp311-win_amd64.whl` (for Python 3.11, 64-bit)
3. Install it:
   ```bash
   pip install C:\Users\YourName\Downloads\PyAudio-0.2.14-cp311-cp311-win_amd64.whl
   ```

> **Note:** The app still runs without PyAudio — voice input is simply disabled and the text input bar is used instead.

---

## Configuration

Open `main.py` and edit the CONFIG section near the top:

```python
# ── CONFIG ────────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = "YOUR_ANTHROPIC_API_KEY_HERE"   # ← paste your key here
OLLAMA_BASE_URL   = "http://localhost:11434"         # ← change if Ollama runs elsewhere
```

### Getting an Anthropic API key
1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Create an account and go to **API Keys**
3. Generate a new key and paste it into the config

> **Claude is optional.** If you only want to use Ollama (local, free, no key needed), leave the API key as-is and select OLLAMA in the engine selector.

### Customising the JARVIS personality

The `SYSTEM_PROMPT` constant controls JARVIS's character and behaviour:

```python
SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S (Just A Rather Very Intelligent System), ..."
)
```

Edit this string to change tone, verbosity, language, or add custom instructions.

The `VISION_PROMPT` constant controls what JARVIS says when analysing camera frames:

```python
VISION_PROMPT = (
    "You are J.A.R.V.I.S. Describe what you see in this image as JARVIS would..."
)
```

---

## Running the App

Make sure your virtual environment is active, then:

```bash
python main.py
```

On first launch JARVIS will:
1. Initialise the TTS engine and detect available system voices
2. Start the always-on microphone listener in a background thread
3. Auto-detect and list all installed Ollama models
4. Display: *"All systems nominal. Camera, voice, and system commands ready. Good day, sir."*

---

## Voice Commands Reference

JARVIS listens continuously. Just speak — no wake word is needed.

### Camera

| Say | What happens |
|---|---|
| *"turn on the camera"* | Opens webcam, live feed appears in right panel |
| *"open camera"* / *"start camera"* / *"enable camera"* | Same as above |
| *"turn off the camera"* | Closes webcam and clears the feed panel |
| *"close camera"* / *"stop camera"* / *"disable camera"* | Same as above |
| *"take a snapshot"* | Saves a timestamped `.jpg` to your Desktop |
| *"take a photo"* / *"capture"* / *"screenshot"* | Same as above |

### Vision & Scene Analysis

| Say | What happens |
|---|---|
| *"what do you see"* | JARVIS captures the current frame and describes the scene |
| *"what can you see"* | Same |
| *"describe what you see"* | Same |
| *"look around"* | Same |
| *"describe my surroundings"* | Same |
| *"who is in the room"* | Same |
| *"how do I look"* | Same — JARVIS describes your appearance |
| *"what do I look like"* | Same |
| *"analyze the scene"* | Same |
| *"scan the room"* | Same |

> Camera must be **on** before requesting vision analysis.

### Applications

| Say | What happens |
|---|---|
| *"open notepad"* / *"launch notepad"* | Opens Notepad |
| *"open browser"* / *"open chrome"* / *"open edge"* | Opens default browser to Google |
| *"open calculator"* | Opens Windows Calculator |
| *"open file explorer"* / *"open files"* | Opens File Explorer |
| *"open task manager"* | Opens Task Manager |
| *"open settings"* / *"system settings"* | Opens Windows Settings |

### Volume & Audio

| Say | What happens |
|---|---|
| *"increase volume"* / *"volume up"* / *"louder"* | Increases system volume (5 steps) |
| *"turn up volume"* / *"raise volume"* | Same |
| *"decrease volume"* / *"volume down"* / *"quieter"* | Decreases system volume (5 steps) |
| *"lower volume"* / *"turn down volume"* | Same |
| *"mute"* / *"silence"* / *"mute volume"* | Mutes system audio |
| *"unmute"* | Restores audio |

### Media Playback

| Say | What happens |
|---|---|
| *"play"* / *"pause media"* / *"play pause"* | Sends media play/pause key |
| *"next track"* / *"next song"* / *"skip song"* | Sends media next-track key |

### System Power & Security

| Say | What happens |
|---|---|
| *"lock the computer"* / *"lock screen"* / *"lock workstation"* | Locks Windows immediately |
| *"sleep"* / *"hibernate"* | Puts computer to sleep |
| *"shutdown"* / *"shut down computer"* | Shuts down after 10-second delay |
| *"restart"* / *"reboot"* | Restarts after 10-second delay |

### Conversation

| Say | What happens |
|---|---|
| *"clear chat"* / *"clear conversation"* | Wipes chat log and conversation memory |
| *"reset memory"* / *"forget everything"* | Same |
| *Anything else* | Sent to the AI engine as a conversation message |

---

## Camera & Vision System

### How it works

The `CameraManager` class wraps OpenCV's `VideoCapture`. When activated:

1. OpenCV opens the default webcam at index `0`
2. The UI starts a `~30 fps` frame update loop (`_update_cam_feed`) using `tkinter.after(33, ...)`
3. Frames are converted: `BGR (OpenCV) → RGB → PIL Image → ImageTk.PhotoImage`
4. The image is displayed in the right panel `cam_label`

### Vision analysis flow

When you say *"what do you see"*:

1. `CameraManager.capture_jpeg_b64()` captures the current frame
2. The frame is JPEG-encoded at 85% quality and base64-encoded
3. The base64 image is sent to the AI:
   - **Claude:** Uses the Messages API with `image` content type — full multimodal vision
   - **Ollama:** Sends the image in the `images` field — requires a vision-capable model (e.g. LLaVA)
4. The AI describes the scene in JARVIS character
5. The description is displayed in chat and spoken aloud

### Snapshots

`CameraManager.save_snapshot()` saves the current frame as:
```
~/Desktop/jarvis_snapshot_YYYYMMDD_HHMMSS.jpg
```

### Vision model requirements

| Engine | Requirement |
|---|---|
| Claude | Any Claude model with vision (claude-opus-4, claude-sonnet-4) |
| Ollama | A vision-capable model such as `llava`, `llava:13b`, `bakllava` |

To pull a vision model for Ollama:
```bash
ollama pull llava
```

---

## AI Engines

### Ollama (Local — default)

Runs AI models entirely on your own machine. Free, private, no internet required for inference.

- JARVIS auto-discovers all installed models via `GET /api/tags`
- Models are listed in the dropdown automatically on launch
- Click `↺` to refresh if you install new models while the app is running
- System prompt is injected as the first message with `role: system`

Recommended models from your installed list:

| Model | Best for |
|---|---|
| `mistral:7b-instruct` | General conversation, fast responses |
| `phi3:3.8b` | Lightweight, quick, decent quality |
| `codellama:7b-instruct` | Technical questions, code help |
| `llava` (pull separately) | Vision / camera analysis |

### Claude (Cloud)

Uses Anthropic's Claude API for higher-quality responses and built-in vision capability.

Available models in the dropdown:

| Model | Description |
|---|---|
| `claude-sonnet-4-20250514` | Fast, smart, best for general use |
| `claude-opus-4-20250514` | Most capable, best for complex tasks and vision |
| `claude-haiku-4-5-20251001` | Fastest and cheapest |

Vision analysis always uses `claude-opus-4-20250514` for best accuracy regardless of the selected model.

**Requires:** API key configured in the `ANTHROPIC_API_KEY` constant.

### Switching engines

Use the `OLLAMA` / `CLAUDE` radio buttons in the model bar. The model dropdown updates automatically. Conversation history is preserved when switching.

---

## UI Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  [ARC]  J . A . R . V . I . S          STARK INDUSTRIES   READY │
├─────────────────────────────────────────────────────────────────┤
│  ◉  LISTENING...                               CAM: ON          │
├─────────────────────────────────────────────────────────────────┤
│  ENGINE: ○ OLLAMA  ○ CLAUDE   MODEL: [mistral:7b-instruct ▼] ↺  │
├──────────────────────────────────┬──────────────────────────────┤
│                                  │     VISUAL FEED              │
│   CHAT LOG                       │  ┌──────────────────────┐   │
│                                  │  │                      │   │
│   J.A.R.V.I.S  [09:11:50]       │  │   Live webcam feed   │   │
│     All systems nominal...       │  │                      │   │
│   ─────────────────────────      │  └──────────────────────┘   │
│   YOU  [09:12:03]                │  say "what do you see"       │
│     turn on the camera           │                              │
│   ─────────────────────────      │                              │
│                                  │                              │
├──────────────────────────────────┴──────────────────────────────┤
│  STARK://  [_______________________________________]             │
└─────────────────────────────────────────────────────────────────┘
```

### UI elements

| Element | Description |
|---|---|
| **Arc reactor** | Animated SVG-style canvas — rotates rings, pulses core. Purely decorative |
| **Status indicator** | Top-right dot + text — shows current state (LISTEN / STT / SPEAK / READY) |
| **Mic status bar** | Full-width bar below header — large text showing microphone state with colour coding |
| **CAM indicator** | Top-right of mic bar — shows `CAM: ON` (green) or `CAM: OFF` (grey) |
| **Engine/model bar** | Radio buttons to switch Ollama/Claude, dropdown for specific model |
| **Chat log** | Scrollable transcript — JARVIS replies in cyan, user in amber, commands in purple |
| **Visual feed panel** | Right side — 284×213 live webcam stream at ~30fps |
| **Text input** | Bottom bar — fallback input when voice is unavailable, also works alongside voice |

### Colour scheme

| Colour | Hex | Used for |
|---|---|---|
| Cyan | `#00d4ff` | JARVIS replies, UI accents |
| Amber | `#ffb400` | User messages |
| Green | `#00ff88` | Online status, listening indicator |
| Red | `#ff4444` | Errors |
| Orange | `#ff8800` | "JARVIS speaking" state |
| Purple | `#aa44ff` | System command log entries |
| Dark navy | `#020c18` | Main background |

---

## Architecture & Code Structure

### Classes

#### `TTSWorker(threading.Thread)`
Manages text-to-speech in a dedicated background thread.

- Runs a queue-based loop — receives text strings, speaks them one at a time
- **Key fix:** Creates a **brand new `pyttsx3` engine instance for every utterance**. This solves the Windows bug where `pyttsx3` silently stops speaking after the first `runAndWait()` call if the same engine is reused
- Detects preferred voice at startup (looks for "david", "mark", "male" in voice names)
- `speaking` boolean flag lets the app know when TTS is active
- `speak(text)` flushes the queue so new speech interrupts stale queued items

#### `CameraManager`
Wraps OpenCV webcam access with thread safety.

- `start()` — opens `VideoCapture(0)`, returns `(success, message)`
- `stop()` — releases the capture device
- `read_frame()` — thread-safe frame read, returns `(success, bgr_frame)`
- `capture_jpeg_b64()` — encodes current frame as base64 JPEG for sending to vision AI
- `save_snapshot()` — writes a JPEG to `~/Desktop/jarvis_snapshot_<timestamp>.jpg`
- All methods use a `threading.Lock` to prevent concurrent access

#### `SystemCommands`
Static class mapping voice intent strings to OS actions.

- `run(text, camera)` — matches lowercase text against known command patterns
- Returns `(success: bool, message: str, action: str)` tuple
- `action` is a special string for actions that need UI-side handling (`"camera_on"`, `"camera_off"`, `"clear_chat"`, `"shutdown_confirm"`, `"restart_confirm"`)
- If text matches no command, returns `action = "not_a_command"` so it falls through to the AI

#### `VoiceListener(threading.Thread)`
Permanent always-on microphone listening loop.

- Starts a blocking `r.listen()` call with no timeout — waits indefinitely for speech
- Uses `sr.Recognizer` with `dynamic_energy_threshold = True` for automatic noise calibration
- `block()` — pauses listening (called while JARVIS is thinking/speaking)
- `unblock()` — resumes listening (called after TTS finishes)
- Uses a `threading.Event` (`_blocked`) to pause/resume without killing the thread
- State changes are dispatched via `on_state_change(state)` callback to the UI thread

#### `JarvisApp(tk.Tk)`
Main application class — owns the UI, coordinates all subsystems.

Key methods:

| Method | Purpose |
|---|---|
| `_build_ui()` | Constructs all tkinter widgets |
| `_handle_input(text)` | Entry point for all input — voice or text |
| `_process_input(text)` | Routes input: vision command → system command → AI |
| `_do_vision_analysis()` | Captures frame and dispatches to `_send_vision_to_ai` |
| `_send_vision_to_ai(b64)` | Sends frame to Claude or Ollama vision API |
| `_handle_cmd_result(ok, msg, action)` | Handles special action returns from SystemCommands |
| `_run_ai_reply()` | Starts animated "thinking..." indicator, spawns fetch thread |
| `_fetch_ai_reply(stop_dots)` | Calls Ollama or Claude API, posts result to UI |
| `_finish_busy()` | Clears busy flag, waits for TTS to finish, unblocks mic |
| `_wait_then_unblock()` | Polls `tts.speaking` until audio is done, then re-opens mic |
| `_start_cam_feed()` | Starts the 30fps frame update loop |
| `_update_cam_feed()` | Called every 33ms via `after()` — reads frame, converts, displays |

---

## Threading Model

JARVIS uses multiple threads to keep the UI responsive at all times:

```
Main Thread (tkinter)
  ├── Arc reactor animation (after loop, 50ms)
  ├── Blink animation (after loop, 900ms)
  ├── Camera feed display (after loop, 33ms)
  └── All UI updates (via .after(0, ...) callbacks)

TTSWorker Thread (daemon)
  └── Speaks text from queue, one at a time

VoiceListener Thread (daemon)
  └── Permanent mic listen loop
        ├── Blocked when JARVIS is thinking/speaking
        └── Callbacks posted to main thread via .after(0, ...)

AI Fetch Thread (daemon, per request)
  └── Calls Ollama or Claude API
        └── Posts result back to main thread via .after(0, ...)

Vision Fetch Thread (daemon, per request)
  └── Sends base64 image to vision API
        └── Posts result back to main thread via .after(0, ...)

TTS Wait Thread (daemon, per reply)
  └── Polls tts.speaking until done, then unblocks VoiceListener
```

**Rule:** Only the main thread ever touches tkinter widgets. Background threads communicate back via `self.after(0, callback)`.

---

## Known Issues & Fixes Applied

### 1. TTS only speaks once (Windows)
**Problem:** `pyttsx3` on Windows silently fails after the first `runAndWait()` if the same engine object is reused across calls.

**Fix:** A brand new `pyttsx3.init()` engine is created for every utterance and destroyed after `runAndWait()`. This adds minor overhead but guarantees every response is spoken.

### 2. App crashes on startup if PyAudio missing
**Problem:** `sr.Microphone()` was called at `__init__` time — if PyAudio was not installed, the entire app crashed before the window appeared.

**Fix:** Microphone is now lazy-initialised — only created on first use inside the listener thread. The app starts cleanly without PyAudio; the mic status bar shows an install message instead.

### 3. Ghost `[SYS]` messages on startup
**Problem:** The mic button was triggering `_toggle_listen` unexpectedly at startup due to `tkinter` widget state changes firing the command callback.

**Fix:** PyAudio check moved to the top of `_toggle_listen`. MIC button is fully disabled at startup if PyAudio is not installed.

### 4. JARVIS speaks over itself / mic picks up JARVIS's voice
**Fix:** `VoiceListener.block()` is called the moment any input is received. The mic only reopens after `TTSWorker.speaking` becomes `False` **and** the TTS queue is empty, plus a 1-second buffer.

### 5. `letterSpacing` crash
**Problem:** `tk.Label` does not support a `letterSpacing` option — caused a `TclError` crash.

**Fix:** Replaced with spaced text: `"J . A . R . V . I . S"`.

---

## Troubleshooting

### "ollama not running" in dropdown
Make sure Ollama is running before launching JARVIS:
```bash
ollama serve
```
Then click `↺` to refresh the model list.

### Voice input not working
1. Check PyAudio is installed: `python -c "import pyaudio; print('ok')"`
2. Check microphone is set as default input in Windows Sound settings
3. Check the mic status bar — it will show the specific error

### JARVIS not speaking
1. Check the `VOICE OUT` checkbox is ticked in the model bar
2. Test pyttsx3: `python -c "import pyttsx3; e=pyttsx3.init(); e.say('test'); e.runAndWait()"`

### Camera not opening
1. Check no other app has the webcam open (Teams, Zoom, etc.)
2. Check OpenCV: `python -c "import cv2; print(cv2.__version__)"`
3. If you have multiple cameras, the app uses index `0` (change `VideoCapture(0)` to `VideoCapture(1)` etc.)

### Vision says "requires Claude API key or Ollama vision model"
- For Claude: ensure your API key is set and the Claude engine is selected
- For Ollama: pull a vision model: `ollama pull llava`

### Shutdown/restart executing unexpectedly
The shutdown and restart commands execute after a 10-second delay. Close the app window within those 10 seconds to cancel (closing kills the daemon thread).

---

## Extending JARVIS

### Adding new voice commands

Open `SystemCommands.run()` and add a new block following the same pattern:

```python
if any(x in c for x in ("open spotify", "launch spotify", "play spotify")):
    subprocess.Popen(["spotify.exe"])
    return True, "Spotify launched, sir.", None
```

Return values:
- `(True/False, "message to speak", None)` — for simple commands
- `(True, "message", "special_action_key")` — if the UI needs to do something extra (handle in `_handle_cmd_result`)

### Adding new vision triggers

In `_process_input()`, add phrases to the vision detection block:

```python
if any(x in tl for x in ("what do you see", "read the text", ...)):
```

### Changing the AI voice

In `TTSWorker.__init__()`, modify the voice selection logic:

```python
for v in voices:
    if "zira" in v.name.lower():   # Windows Zira (female)
        self._voice_id = v.id
        break
```

Run this to list available voices:
```python
import pyttsx3
e = pyttsx3.init()
for v in e.getProperty("voices"):
    print(v.id, v.name)
```

### Using a different webcam

Change the camera index in `CameraManager.start()`:
```python
self.cap = cv2.VideoCapture(1)  # second camera
```

### Running on macOS / Linux

Most features work cross-platform. Windows-specific items to replace:

| Feature | Windows | macOS/Linux replacement |
|---|---|---|
| Lock screen | `rundll32.exe user32.dll,LockWorkStation` | `pmset displaysleepnow` / `gnome-screensaver-command -l` |
| Volume keys | PowerShell `sendKeys` | `osascript` / `pactl` |
| Sleep | PowerShell Forms | `pmset sleepnow` / `systemctl suspend` |
| Notepad | `notepad.exe` | `open -a TextEdit` / `gedit` |

---

## File Structure

```
jarvis/
├── main.py          # Entire application — single file
├── README.md        # This file
└── jarvis-env/      # Virtual environment (not committed to git)
```

All code lives in `main.py`. The project is intentionally single-file for simplicity and portability.

---

## Dependencies Summary

```
anthropic>=0.20.0
SpeechRecognition>=3.10.0
pyttsx3>=2.90
requests>=2.28.0
opencv-python>=4.8.0
Pillow>=10.0.0
pyaudio>=0.2.14
```

Install all at once:
```bash
pip install anthropic speechrecognition pyttsx3 requests opencv-python pillow pyaudio
```

---

*Built with Python 3.11 · tkinter · OpenCV · pyttsx3 · SpeechRecognition · Anthropic Claude · Ollama*

*"I have a preferred exit strategy, sir." — J.A.R.V.I.S*