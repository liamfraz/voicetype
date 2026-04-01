"""
VoiceType — Voice-to-keyboard for Windows.
Hold Ctrl+Shift+V to dictate. Release to stop. Text is typed at cursor.
Press Ctrl+Shift+Q to quit.

Requirements (Windows):
    pip install SpeechRecognition pyaudio keyboard

Uses Google's free Speech Recognition API (no API key needed, no AI processing).
Text is pasted via clipboard for full Unicode support.
"""

import threading
import time
import ctypes

import speech_recognition as sr
import keyboard

# ── Config ──────────────────────────────────────────────────────────────
HOLD_KEY = "ctrl+shift+v"       # Hold to dictate
QUIT_KEY = "ctrl+shift+q"       # Quit the app
LANGUAGE = "en-AU"              # Recognition language

# ── State ───────────────────────────────────────────────────────────────
recognizer = sr.Recognizer()
mic = sr.Microphone()
is_listening = False
listen_thread = None
stop_event = threading.Event()


def paste_text(text: str):
    """Copy text to clipboard via Win32 API and paste with Ctrl+V."""
    CF_UNICODETEXT = 13
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    # Open clipboard, empty it, set Unicode text, close
    user32.OpenClipboard(0)
    user32.EmptyClipboard()

    # Allocate global memory for the string
    data = text.encode("utf-16-le") + b"\x00\x00"
    h_mem = kernel32.GlobalAlloc(0x0042, len(data))  # GMEM_MOVEABLE | GMEM_ZEROINIT
    ptr = kernel32.GlobalLock(h_mem)
    ctypes.memmove(ptr, data, len(data))
    kernel32.GlobalUnlock(h_mem)

    user32.SetClipboardData(CF_UNICODETEXT, h_mem)
    user32.CloseClipboard()

    # Simulate Ctrl+V to paste
    keyboard.press_and_release("ctrl+v")


def calibrate():
    """Quick ambient noise calibration on startup."""
    print("[voicetype] Calibrating for ambient noise...")
    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)
    print("[voicetype] Calibration done.")


def listen_and_type():
    """Record while key is held, recognise, then type the result."""
    global is_listening
    is_listening = True
    stop_event.clear()
    print("[voicetype] 🎙  Listening...")

    with mic as source:
        # Use a short phrase_time_limit so it stays responsive
        audio_chunks: list[sr.AudioData] = []
        while not stop_event.is_set():
            try:
                chunk = recognizer.listen(source, timeout=0.5, phrase_time_limit=5)
                audio_chunks.append(chunk)
            except sr.WaitTimeoutError:
                continue

    is_listening = False

    if not audio_chunks:
        print("[voicetype] No audio captured.")
        return

    # Combine chunks and recognise
    for chunk in audio_chunks:
        try:
            text = recognizer.recognize_google(chunk, language=LANGUAGE)
            if text:
                print(f"[voicetype] Recognised: {text}")
                time.sleep(0.15)
                paste_text(text + " ")
        except sr.UnknownValueError:
            pass
        except sr.RequestError as e:
            print(f"[voicetype] Recognition error: {e}")


def on_hold():
    """Called when the hold-key is pressed."""
    global listen_thread
    if is_listening:
        return
    listen_thread = threading.Thread(target=listen_and_type, daemon=True)
    listen_thread.start()


def on_release():
    """Called when the hold-key is released."""
    stop_event.set()


def main():
    print("╔══════════════════════════════════════════╗")
    print("║          VoiceType for Windows           ║")
    print("╠══════════════════════════════════════════╣")
    print(f"║  Hold  {HOLD_KEY:<16} to dictate     ║")
    print(f"║  Press {QUIT_KEY:<16} to quit        ║")
    print("╚══════════════════════════════════════════╝")
    print()

    calibrate()
    print("[voicetype] Ready. Hold the hotkey and speak.\n")

    keyboard.on_press_key(
        HOLD_KEY.split("+")[-1],
        lambda e: on_hold() if keyboard.is_pressed(HOLD_KEY) else None,
    )
    keyboard.on_release_key(
        HOLD_KEY.split("+")[-1],
        lambda e: on_release(),
    )
    keyboard.wait(QUIT_KEY)
    print("[voicetype] Goodbye.")


if __name__ == "__main__":
    main()
