"""The web page. Start it with: streamlit run app.py"""
import json
from html import escape
from pathlib import Path
from uuid import uuid4

import streamlit as st

from checkin import SUMMARY_QUESTION, UPDATED, CheckIn
from fields import FIELDS, describe
from gemini_reader import has_key
from safety import EMERGENCY_MESSAGE
from voice import read_aloud

DISCLAIMER = ("Hackathon prototype. Not a medical device. It gives no medical advice and "
              "uses made-up data only.")

st.set_page_config(page_title="Daily check-in", page_icon=":material/chat_bubble:", layout="centered")
st.html(Path(__file__).with_name("style.css"))
quiet = st.container(key="quiet")  # holds things that shouldn't take up room on the page
quiet.html(f'<div class="notice">{DISCLAIMER}</div>')


def start():
    st.session_state.chat = CheckIn()
    st.session_state.chat_id = uuid4().hex
    st.session_state.recording = 0  # a new number gives a fresh, empty recorder
    st.session_state.replays = 0
    st.session_state.voice_toggle = st.session_state.get("voice", False)  # so the toggle shows the real setting


def voice_switch():
    """The Voice mode toggle. Its setting is kept while pages without the toggle are showing."""
    if "voice_toggle" not in st.session_state:
        st.session_state.voice_toggle = st.session_state.get("voice", False)
    st.toggle("Voice mode: hear the questions and answer by speaking", key="voice_toggle",
              on_change=lambda: st.session_state.update(voice=st.session_state.voice_toggle))


def speak(chat):
    """Read the newest fixed text aloud, once."""
    if not st.session_state.get("voice"):
        read_aloud("", "off")
        return
    moment = (st.session_state.chat_id, chat.stage, len(chat.messages), st.session_state.recording,
              bool(chat.heard), st.session_state.replays)
    read_aloud(chat.aloud(), "-".join(map(str, moment)))


def hear_again():
    st.session_state.replays += 1


def show_header(step="", filled=0):
    """The blue bar on top of the card, with one progress segment for each question."""
    total = len(FIELDS)
    bar = "".join(f'<span class="{"filled" if number < filled else ""}"></span>' for number in range(total))
    progress = (f'<div class="step">{step}</div><div class="bar" role="progressbar" aria-label="{step}" '
                f'aria-valuemin="0" aria-valuemax="{total}" aria-valuenow="{filled}">{bar}</div>') if step else ""
    with st.container(key="header"):
        st.html(f'<div class="header"><div class="name">Daily check-in</div>{progress}</div>')


def show_rows(rows):
    """Labels and values side by side. escape() keeps patient words as plain text."""
    st.html('<dl class="rows">' + "".join(
        f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>" for label, value in rows) + "</dl>")


def open_at_top(chat):
    """Scroll up when something new appears, so it isn't hidden."""
    st.html(f"""<script>/* {st.session_state.chat_id} {chat.stage} {len(chat.messages)} */
      document.querySelector('[data-testid="stMain"]')?.scrollTo(0, 0);</script>""",
            unsafe_allow_javascript=True)


def show_latest(chat):
    """The current question as the headline, with the last answer and any notes in smaller text."""
    if chat.stage == "asking":
        prompts = [FIELDS[chat.field]["question"], FIELDS[chat.field]["ask_again"]]
    else:
        prompts = [SUMMARY_QUESTION, UPDATED]
    latest, last_answer = [], None
    for message in reversed(chat.messages):
        if message["who"] == "patient":
            last_answer = message["text"]
            break
        latest.insert(0, message["text"])
    headline = next((text for text in reversed(latest) if text in prompts), prompts[0])
    notes = list(dict.fromkeys(text for text in latest if text not in prompts))[-2:]

    if last_answer and chat.stage == "asking":
        with st.container(key="before"):
            st.text(f"You said: {last_answer}" if last_answer != "(Skipped)" else "You skipped the last question.")
    if notes:
        with st.container(key="notes"):
            for note in notes:
                st.text(note)
    st.title(headline, anchor=False)


chat = st.session_state.get("chat")

if not has_key():
    show_header()
    st.error("The Gemini key is missing. Put it in the .env file, then restart the app. The README shows how.")
    st.stop()

if chat is None:
    show_header()
    st.title("How are you today?", anchor=False)
    st.write("A few short questions for your care team. It takes about two minutes.")
    st.button("Start my check-in", type="primary", width="stretch", on_click=start)
    voice_switch()
    st.stop()

voice_on = st.session_state.get("voice", False)
with quiet:
    open_at_top(chat)
    speak(chat)

if chat.stage == "emergency":
    with st.container(key="emergency"):
        st.markdown(EMERGENCY_MESSAGE)
    if voice_on:
        st.button("Hear it again", width="stretch", on_click=hear_again)
    st.button("Start a new check-in", width="stretch", on_click=start)
    st.stop()

if chat.stage == "done":
    show_header("Finished", len(FIELDS))
    st.title(chat.messages[-1]["text"], anchor=False)
    st.header("Your record for the care team", anchor=False)
    show_rows((name, "(empty)" if value is None else str(value)) for name, value in chat.record.items())
    st.download_button("Save this record", json.dumps(chat.record, indent=2, ensure_ascii=False),
                       "check-in-record.json", "application/json", width="stretch")
    st.button("Start a new check-in", width="stretch", on_click=start)
    st.stop()

asking = chat.stage == "asking"
if asking:
    show_header(f"Question {chat.position + 1} of {len(FIELDS)}", chat.position + 1)
else:
    show_header("Your summary", len(FIELDS))
show_latest(chat)

if not asking:
    show_rows((rule["label"], describe(field, chat.record[field])) for field, rule in FIELDS.items())
    if not chat.heard:  # while spoken words are waiting, Send is the button to press
        with st.container(key="confirm"):
            st.button("Yes, that's right", type="primary", width="stretch", on_click=chat.confirm)

if chat.failed_reply:
    if st.button("Try again", type="primary", width="stretch"):
        with st.spinner("Reading your answer..."):
            chat.try_again()
        st.rerun()

# Tapping a number is the same as typing it, so it goes through the same checks.
if chat.field == "pain" and not chat.heard:
    with st.container(key="pain"):
        for number in range(FIELDS["pain"]["min"], FIELDS["pain"]["max"] + 1):
            st.button(str(number), key=f"pain_{number}", on_click=chat.reply, args=(str(number),))

if voice_on:
    if chat.heard:
        with st.container(border=True):
            st.markdown("**I heard:**")
            st.text(chat.heard)
        if st.button("Send", key="send_heard", type="primary", width="stretch"):
            with st.spinner("Reading your answer..."):
                chat.send_heard()
            st.rerun()
        st.button("Try again", key="record_again", width="stretch", on_click=chat.record_again)
    else:
        audio = st.audio_input("Tap the microphone and speak. Tap again to stop.",
                               key=f"recording_{st.session_state.recording}")
        if audio is not None:
            with st.spinner("Listening to your answer..."):
                chat.hear(audio.getvalue())
            st.session_state.recording += 1  # drop this recording
            st.rerun()

if not asking:
    label = "Something wrong? Type what to change"
elif voice_on or chat.field == "pain":
    label = "Or type your answer here"
else:
    label = "Type your answer here"
with st.form("answer", clear_on_submit=True, border=False):
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        typed = st.text_input(label, max_chars=500, autocomplete="off")
        sent = st.form_submit_button("Send", type="primary" if asking and not chat.heard else "secondary")

if sent:
    if typed.strip():
        with st.spinner("Reading your answer..."):
            chat.reply(typed)
        st.rerun()
    else:
        st.info("Please type an answer first." + (" Or press Skip this question." if asking else ""))

if asking:
    st.button("Skip this question", width="stretch", on_click=chat.skip)
if voice_on:
    st.button("Hear it again", width="stretch", on_click=hear_again)
voice_switch()

with st.expander("See the whole chat"):
    for message in chat.messages:
        st.text(("You: " if message["who"] == "patient" else "Check-in: ") + message["text"])
