import speech_recognition as sr
from langchain.tools import tool

def listen():
    """Captures audio and returns text. Used by the GUI."""
    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("🎤 Listening...")
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
            return recognizer.recognize_google(audio)
    except Exception as e:
        print(f"STT Error: {e}")
        return ""

# --- THE FIX: Create the alias for workflow.py ---
transcribe_audio = listen 

@tool
def speech_to_text_tool():
    """Tool for the LLM agent."""
    return listen() 