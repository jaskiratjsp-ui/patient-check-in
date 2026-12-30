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
    """Read text aloud once for each speech_id, with the best English voice there is. Empty text means be quiet."""
    data = json.dumps({"text": text, "id": speech_id}).replace("<", "\\u003c")
    st.html(f"""<script>(() => {{
      const speech = {data};
      const talker = window.speechSynthesis;
      if (!talker || window.checkinLastSpeech === speech.id) return;
      window.checkinLastSpeech = window.checkinMaySpeak = speech.id;
      talker.cancel();
      if (!window.checkinQuietWhenRecording) {{
        window.checkinQuietWhenRecording = true;
        document.addEventListener("click", (event) => {{
          if (event.target.closest('[data-testid="stAudioInput"]')) {{
            window.checkinMaySpeak = null;
            talker.cancel();
          }}
        }}, true);
      }}
      if (!speech.text) return;

      // Best first. If none of these is here, the browser uses its default voice.
      const bestVoice = (onlyInstalled) => {{
        const voices = talker.getVoices().filter((v) => /^en/i.test(v.lang) && (v.localService || !onlyInstalled));
        const american = voices.filter((v) => /^en[-_]US/i.test(v.lang));
        const natural = (v) => /premium|enhanced|natural/i.test(v.name);
        return voices.find((v) => v.name === "Google US English") || american.find(natural) || voices.find(natural)
          || american.find((v) => /^(Samantha|Microsoft (Aria|Jenny|Zira))/.test(v.name))
          || voices.find((v) => /^(Google UK English Female|Daniel|Karen)/.test(v.name));
      }};
      // One sentence at a time, because Chrome can cut off its Google voice in a long message.
      const sentences = speech.text.replace(/([.!?])\\s+/g, "$1\\n").split("\\n");
      const say = (number, onlyInstalled) => {{
        if (window.checkinMaySpeak !== speech.id || number === sentences.length) return;
        const words = window.checkinWords = new SpeechSynthesisUtterance(sentences[number]);
        const voice = bestVoice(onlyInstalled);
        if (voice) words.voice = voice;
        words.lang = voice ? voice.lang : "en-US";
        words.rate = 0.9;  // slightly slow
        let finished = false;
        // The Google voice needs the internet. If it fails or doesn't start, repeat with an installed voice.
        const useInstalled = () => {{
          if (finished || window.checkinMaySpeak !== speech.id) return;
          finished = true;
          clearTimeout(tooSlow);
          talker.cancel();
          say(number, true);
        }};
        const online = voice && !voice.localService;
        const tooSlow = online ? setTimeout(useInstalled, 3000) : 0;
        words.onstart = () => clearTimeout(tooSlow);
        words.onend = () => {{
          if (finished) return;
          finished = true;
          clearTimeout(tooSlow);
          say(number + 1, onlyInstalled);
        }};
        words.onerror = (event) => {{
          if (online && !["canceled", "interrupted", "not-allowed"].includes(event.error)) useInstalled();
          else clearTimeout(tooSlow);
        }};
        talker.speak(words);
      }};
      // Chrome loads its list of voices a moment after the page opens.
      let started = false;
      const start = () => {{
        if (!started) say(0, false);
        started = true;
      }};
      if (talker.getVoices().length) start();
      else {{
        talker.addEventListener("voiceschanged", start, {{once: true}});
        setTimeout(start, 1000);
      }}
    }})();</script>""", unsafe_allow_javascript=True)
