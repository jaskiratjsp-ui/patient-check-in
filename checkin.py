"""The check-in itself: one question at a time, then summary, then record.

The web page (app.py) and the test script both use this, so the tests check the real chat.
"""
import gemini_reader
from fields import FIELDS, check_value
from quick import quick_answer, quick_summary_answer
from safety import EMERGENCY_ALOUD, has_emergency_phrase
from voice import recording_problem

CARE_TEAM = "I can't answer medical questions. Please ask your care team about that."
SUMMARY_QUESTION = "Thank you. Here is your summary. Is it right?"
UPDATED = "Thanks, I've updated your summary. Is it right now?"
WHAT_TO_CHANGE = "Sorry, I'm not sure what to change. Please tell me what's wrong and the right answer, such as \"My pain is 5\"."
AI_TROUBLE = ("Sorry, I can't read replies right now. Your answer wasn't saved. Please wait a minute and press "
              "\"Try again\". If this is an emergency, call 911.")
CHECK_WORDS = "Please check the words on the screen. If they're right, press Send. If not, press Try again."
RECORDING_PROBLEMS = {
    "quiet": "Sorry, I didn't hear any words. Please record again, or type your answer.",
    "long": "Sorry, that was too long for me. Please record a shorter answer, or type it.",
    "unreadable": "Sorry, that recording didn't work. Please record again, or type your answer.",
    "trouble": ("Sorry, I can't listen right now. Please wait a minute and record again, or type your answer. "
                "If this is an emergency, call 911."),
}
FINISHED = "All done. Thank you for checking in today."


class CheckIn:
    def __init__(self, reader=gemini_reader):
        self.reader = reader
        self.record = {field: None for field in FIELDS} | {"confirmed": None}
        self.stage = "asking"  # asking, summary, done or emergency
        self.position = 0
        self.asked_again = []   # fields that needed a second try
        self.advice_asked = []  # where the patient asked a medical question
        self.failed_reply = None
        self.problem = None
        self.heard = None        # words from a recording, waiting for Send or Try again
        self.messages = []
        self._say("Hi! I have a few short questions. You can skip any of them.")
        self._say(FIELDS[self.field]["question"])

    @property
    def field(self):
        return list(FIELDS)[self.position] if self.stage == "asking" else None

    def reply(self, text, is_retry=False):
        """Handle something the patient typed."""
        text = text.strip()
        if not text or self.stage not in ("asking", "summary"):
            return
        self.heard = None
        if not is_retry:
            self.messages.append({"who": "patient", "text": text})

        # Safety first: this happens before any AI call.
        if has_emergency_phrase(text):
            self._stop_for_emergency()
            return

        # Clear, simple replies are read by code. It's instant and uses no AI.
        if self.stage == "summary" and quick_summary_answer(text):
            if quick_summary_answer(text) == "yes":
                self.confirm()
            else:
                self.failed_reply = None
                self.asked_again.append("summary")
                self._say(WHAT_TO_CHANGE)
            return

        try:
            if self.stage == "asking":
                answer = quick_answer(self.field, text) or self.reader.read_answer(self.field, text)
            else:
                answer = self.reader.read_correction(
                    {field: self.record[field] for field in FIELDS}, text)
        except gemini_reader.AIUnavailable as error:
            self.failed_reply = text
            self.problem = str(error)
            self._say(AI_TROUBLE)
            return
        self.failed_reply = None

        # Extra: Gemini noticed an emergency said in other words. The message is still the fixed one.
        if answer["emergency"]:
            self._stop_for_emergency()
            return

        if answer["asks_advice"]:
            self.advice_asked.append(self.field or "summary")
            self._say(CARE_TEAM)
        if self.stage == "asking":
            self._use_answer(answer, text)
        else:
            self._use_correction(answer, text)

    def hear(self, audio):
        """Handle a recording. The audio is only passed on to be written down; it is never kept."""
        if self.stage not in ("asking", "summary"):
            return
        self.heard = None
        problem, words = recording_problem(audio), ""
        if not problem:
            try:
                words = self.reader.transcribe(audio)
            except gemini_reader.AIUnavailable as error:
                self.problem, problem = str(error), "trouble"

        # Safety first: check the words right away, before showing them or using AI again.
        if has_emergency_phrase(words):
            self.messages.append({"who": "patient", "text": words})
            self._stop_for_emergency()
        elif words:
            self.failed_reply = None
            self.heard = words
        else:
            self._say(RECORDING_PROBLEMS[problem or "quiet"])

    def send_heard(self):
        if self.heard:
            self.reply(self.heard)

    def record_again(self):
        self.heard = None

    def aloud(self):
        """The text to read aloud now. It is always fixed text, never the patient's or the AI's words."""
        if self.stage == "emergency":
            return EMERGENCY_ALOUD
        if self.heard:
            return CHECK_WORDS
        latest = []
        for message in reversed(self.messages):
            if message["who"] == "patient":
                break
            latest.insert(0, message["text"])
        return " ".join(latest)

    def try_again(self):
        if self.failed_reply:
            self.reply(self.failed_reply, is_retry=True)

    def skip(self):
        if self.stage == "asking":
            self.heard = None
            self.messages.append({"who": "patient", "text": "(Skipped)"})
            self._next(None)

    def confirm(self):
        if self.stage == "summary":
            self.heard = None
            self.record["confirmed"] = "Yes"
            self.stage = "done"
            self.failed_reply = None
            self._say(FINISHED)

    def _say(self, text):
        self.messages.append({"who": "chat", "text": text})

    def _stop_for_emergency(self):
        self.stage = "emergency"
        self.heard = None
        self.failed_reply = None

    def _next(self, value):
        self.record[self.field] = value
        self.failed_reply = None
        if self.position + 1 < len(FIELDS):
            self.position += 1
            self._say(FIELDS[self.field]["question"])
        else:
            self.stage = "summary"
            self._say(SUMMARY_QUESTION)

    def _use_answer(self, answer, text):
        status = answer["status"]
        if status == "skipped" or (status == "none" and self.field == "symptoms"):
            self._next(None)
            return
        no_pain = status == "none" and self.field == "pain" and answer["value"] == 0
        if status == "answered" or no_pain:
            ok, value = check_value(self.field, answer["value"], answer["quotes"], text)
            if ok:
                self._next(value)
                return
        self.asked_again.append(self.field)
        self._say(FIELDS[self.field]["ask_again"])

    def _use_correction(self, answer, text):
        changes = answer["changes"]
        if answer["status"] == "confirmed" and not changes:
            self.confirm()
            return
        updated = dict(self.record)
        all_ok = answer["status"] == "changed" and bool(changes)
        for change in changes:
            field, action = change.get("field"), change.get("action")
            if field not in FIELDS:
                all_ok = False
            elif action == "clear":
                updated[field] = None
            else:
                ok, value = check_value(field, change.get("value"), change.get("quotes"), text)
                all_ok = all_ok and ok
                if action == "add" and field == "symptoms" and updated[field] and ok:
                    value = f"{updated[field]}; {value}"
                updated[field] = value
        if all_ok:
            self.record = updated
            self._say(UPDATED)
        else:
            self.asked_again.append("summary")
            self._say(WHAT_TO_CHANGE)
