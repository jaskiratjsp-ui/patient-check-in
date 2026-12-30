"""The safety rule. Plain code, no AI. It runs on every typed reply first."""
import re
import unicodedata

EMERGENCY_PHRASES = ["chest pain", "can't breathe", "fainted", "cannot breathe"]

EMERGENCY_MESSAGE = (
    "## Please call 911 now\n\n"
    "You said something that can mean an emergency. "
    "If you can't call, ask someone near you to call for you.\n\n"
    "This check-in has stopped. Nobody is watching this chat, and it can't call for help."
)


# The same message without the heading mark, for reading aloud.
EMERGENCY_ALOUD = EMERGENCY_MESSAGE.replace("## Please call 911 now", "Please call 911 now.")


APOSTROPHES = re.compile(r"['`\u00b4\u02b9\u02bb\u02bc\u02c8\u2018\u2019\u201b\u2032\u2035\uff07]")


def simplify(text):
    """Lower case, no apostrophes, and single spaces, so small typing differences don't matter."""
    text = APOSTROPHES.sub("", text)  # before normalize, which would turn the accent key into a space
    text = APOSTROPHES.sub("", unicodedata.normalize("NFKC", text)).lower()
    text = re.sub(r"[-\u2010-\u2015]", " ", text)
    return " ".join(text.split())


def has_emergency_phrase(reply):
    """True if a phrase is there, whatever the spacing or punctuation: "chest, pain" and "chestpain" count.

    A full stop, ! ? or ; still separates, so "A rash on my chest. Pain is 3." doesn't count.
    """
    visible = "".join(c for c in reply if unicodedata.category(c) != "Cf")  # drop invisible characters
    reply = re.sub(r"\.{2,}", "", simplify(visible))
    reply = re.sub(r"[^\w.!?;]|_", "", reply)
    return any(simplify(phrase).replace(" ", "") in reply for phrase in EMERGENCY_PHRASES)
