"""
io/stt.py - Speech-to-Text module
"""
import os, time, tempfile

def listen_for_command(timeout=10, model="base"):
    try:
        import whisper, sounddevice as sd, numpy as np
        print("[STT] Listening... (speak now)")
        sample_rate = 16000
        audio = sd.rec(int(timeout * sample_rate), samplerate=sample_rate, channels=1, dtype="float32")
        sd.wait()
        temp_path = os.path.join(tempfile.gettempdir(), "localrabbit_audio.wav")
        import scipy.io.wavfile as wav
        wav.write(temp_path, sample_rate, (audio * 32767).astype(np.int16))
        whisper_model = whisper.load_model(model)
        result = whisper_model.transcribe(temp_path)
        text = result.get("text", "").strip()
        print(f"[STT] Transcribed: {text}")
        return text
    except ImportError as e:
        print(f"[STT] Missing dependency: {e}")
        return ""
    except Exception as e:
        print(f"[STT] Error: {e}")
        return ""

def get_text_input_fallback():
    try:
        return input("[INPUT] Enter task (or quit): ").strip()
    except (EOFError, KeyboardInterrupt):
        return "quit"
