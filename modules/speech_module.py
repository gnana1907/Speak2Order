"""
Speak2Order – Speech Recognition Module
Server-side microphone capture and speech-to-text conversion.
Uses the SpeechRecognition library (Google Web Speech API free tier or offline).
"""

_sr_available = False
_recognizer   = None

try:
    import speech_recognition as sr
    _recognizer   = sr.Recognizer()
    _sr_available = True
    print("[Speech] SpeechRecognition library loaded.")
except ImportError:
    print("[Speech] SpeechRecognition library not found. Voice via server mic disabled.")


def is_available() -> bool:
    return _sr_available


def capture_from_microphone(timeout: int = 5) -> dict:
    """
    Record audio from the default microphone and transcribe it.

    Returns:
        { "success": bool, "text": str, "error": str | None }
    """
    if not _sr_available or _recognizer is None:
        return {
            "success": False,
            "text":    "",
            "error":   "SpeechRecognition library not installed on server.",
        }

    try:
        import speech_recognition as sr
        with sr.Microphone() as source:
            _recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("[Speech] Listening …")
            audio = _recognizer.listen(source, timeout=timeout, phrase_time_limit=10)

        text = _recognizer.recognize_google(audio)
        print(f"[Speech] Recognised: {text}")
        return {"success": True, "text": text, "error": None}

    except sr.WaitTimeoutError:
        return {"success": False, "text": "", "error": "No speech detected within timeout."}
    except sr.UnknownValueError:
        return {"success": False, "text": "", "error": "Could not understand audio."}
    except sr.RequestError as e:
        return {"success": False, "text": "", "error": f"Speech service error: {e}"}
    except Exception as e:
        return {"success": False, "text": "", "error": str(e)}
