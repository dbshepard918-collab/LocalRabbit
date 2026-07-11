"""
io/tts.py - Text-to-Speech module
"""
import threading

def speak(text, rate=175, volume=0.9):
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", rate)
        engine.setProperty("volume", volume)
        voices = engine.getProperty("voices")
        if len(voices) > 1:
            engine.setProperty("voice", voices[1].id)
        engine.say(text)
        engine.runAndWait()
    except ImportError:
        print(f"[TTS] pyttsx3 not installed. Text: {text}")
    except Exception as e:
        print(f"[TTS] Error: {e}. Text: {text}")

def speak_async(text, rate=175):
    thread = threading.Thread(target=speak, args=(text, rate), daemon=True)
    thread.start()

def greet():
    speak("Local Rabbit agent ready. What would you like me to do?")

def goodbye():
    speak_async("Task complete. Local Rabbit signing off.")
