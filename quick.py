"""Reads clear, simple answers with plain code, so they don't need AI.

The whole reply must match. Anything extra, unclear or unusual returns None and goes to Gemini,
which also looks for emergencies said in other words.
"""
import re

from fields import MOODS
from safety import simplify

WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
WHOLE = r"(?:\d{1,3}|" + "|".join(WORDS) + ")"
OPENING = r"(?:(?:okay|ok|um|well|maybe|about|around|probably|its|it is|id say|like|just|a|an|i slept|i slept for|my pain is) )*"
PAIN = re.compile(rf"{OPENING}(?P<number>{WHOLE})(?: out of (?:10|ten))?")
SLEEP = re.compile(rf"{OPENING}(?P<number>\d{{1,3}}(?:\.\d+)?|{'|'.join(WORDS)})(?P<half> and a half)?(?: hours?)?")
SKIP = {"skip", "skip it", "skip this", "skip please", "skip it please", "skip this question"}
NO_SYMPTOMS = {"no", "nope", "none", "no symptoms", "no symptoms today"}
NO_PAIN = {"no pain", "none", "no pain today", "no pain at all"}
YES = {"yes", "yep", "yeah", "yes thats right", "thats right", "correct"}
NO = {"no", "nope", "thats wrong", "no thats wrong"}


def tidy(reply):
    """Simplify, drop commas, and drop a full stop or exclamation mark at the end. Question marks stay."""
    return " ".join(re.sub(r",(?!\d)", " ", simplify(reply)).strip(" .!").split())


def quick_answer(field, reply):
    """Return the same kind of answer Gemini gives, or None if Gemini should read it."""
    if re.search(r"[-\u2010-\u2015\u2212]\s*\d", reply):
        return None  # a minus sign or a range
    text = tidy(reply)
    if text in SKIP:
        return _answer("skipped", reply)
    if field == "mood":
        for value, label in MOODS.items():
            if text == label.lower():
                return _answer("answered", reply, value)
    if field == "pain":
        if text in NO_PAIN:
            return _answer("answered", reply, 0)
        match = PAIN.fullmatch(text)
        if match:
            return _answer("answered", reply, _number(match["number"]))
    if field == "sleep_hours":
        match = SLEEP.fullmatch(text)
        if match and not (match["half"] and "." in match["number"]):
            return _answer("answered", reply, _number(match["number"]) + (0.5 if match["half"] else 0))
    if field == "symptoms":
        if text in NO_SYMPTOMS:
            return _answer("none", reply)
        if text in YES:
            return _answer("unclear", reply)  # yes, but which symptoms? Ask again
    return None


def quick_summary_answer(reply):
    """Return "yes", "no" or None for a reply to the summary."""
    text = tidy(reply)
    return "yes" if text in YES else "no" if text in NO else None


def _number(text):
    return WORDS.index(text) if text in WORDS else float(text)


def _answer(status, reply, value=None):
    return {"status": status, "value": value, "quotes": [reply], "asks_advice": False, "emergency": False}
