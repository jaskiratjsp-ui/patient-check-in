"""Voice mode helpers: check a recording, and read fixed text aloud in the browser."""
import array
import io
import json
import wave

import streamlit as st

MAX_SECONDS = 60
QUIET = 150  # loudest point of the recording, out of 32767. Below this there is no speech.


def recording_problem(audio):
    """Return "quiet", "long", "unreadable" or None. Plain code, so silence never uses up an AI request."""
    try:
        with wave.open(io.BytesIO(audio)) as file:
            seconds = file.getnframes() / file.getframerate()
            if file.getsampwidth() != 2:
                return "unreadable"
            if seconds > MAX_SECONDS:
                return "long"
            samples = array.array("h", file.readframes(file.getnframes()))
    except (wave.Error, EOFError, ValueError, ZeroDivisionError):
        return "unreadable"
    loudest = max((abs(s) for s in samples), default=0)
    return "quiet" if seconds < 0.3 or loudest < QUIET else None


def read_aloud(text, speech_id):
    """Read text aloud once for each speech_id, with the browser's own voice. Empty text means be quiet."""
    data = json.dumps({"text": text, "id": speech_id}).replace("<", "\\u003c")
    st.html(f"""<script>(() => {{
      const speech = {data};
      const talker = window.speechSynthesis;
      if (!talker || window.checkinLastSpeech === speech.id) return;
      window.checkinLastSpeech = speech.id;
      talker.cancel();
      if (!window.checkinQuietWhenRecording) {{
        window.checkinQuietWhenRecording = true;
        document.addEventListener("click", (event) => {{
          if (event.target.closest('[data-testid="stAudioInput"]')) talker.cancel();
        }}, true);
      }}
      if (!speech.text) return;
      const words = new SpeechSynthesisUtterance(speech.text);
      words.lang = "en-US";
      words.rate = 0.95;
      talker.speak(words);
    }})();</script>""", unsafe_allow_javascript=True)
