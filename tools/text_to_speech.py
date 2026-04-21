import pyttsx3
import threading
from langchain.tools import tool

# Initialize once at the module level
_engine = pyttsx3.init()

# Optimization: Adjust rate and volume once
_engine.setProperty('rate', 175)  # Slightly faster than default (200 is fast)
_engine.setProperty('volume', 1.0)

def _speech_worker(text: str):
    """Internal worker to handle the blocking engine call."""
    # We re-init or use a lock if multiple threads try to talk
    # pyttsx3 is finicky with threads, so we wrap the run loop
    temp_engine = pyttsx3.init()
    temp_engine.setProperty('rate', 185) 
    temp_engine.say(text)
    temp_engine.runAndWait()

def speak(text: str) -> None:
    """
    Non-blocking speak function. 
    Starts a background thread so the UI/Chat remains responsive.
    """
    if not text.strip():
        return
        
    # Run speech in a separate thread so it doesn't stop your LLM
    thread = threading.Thread(target=_speech_worker, args=(text,), daemon=True)
    thread.start()

@tool
def speak_text(text: str) -> str:
    """
    Speak text aloud using offline TTS.
    """
    speak(text)
    return "Speech output started in background."