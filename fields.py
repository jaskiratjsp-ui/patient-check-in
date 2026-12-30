"""The questions, and the rules for each field (from the Record tab of the Excel file).

To add a question, add one more block to FIELDS. The chat, summary and record all use this list.
"""
from safety import simplify

MOODS = {1: "Very low", 2: "Low", 3: "Okay", 4: "Good", 5: "Very good"}

FIELDS = {
    "mood": {
        "label": "Mood",
        "question": "How is your mood today?",
        "ask_again": "Sorry, I didn't quite get that. Is your mood very low, low, okay, good or very good?",
        "type": "whole number", "min": 1, "max": 5,
        "ai_rule": "Mood. 1 very low (awful, terrible), 2 low (a bit low, not good), 3 okay (so-so, not great "
                   "but not terrible), 4 good (pretty good), 5 very good (great, wonderful).",
    },
    "pain": {
        "label": "Pain",
        "question": "How bad is your pain, from 0 to 10? 0 is no pain and 10 is the worst.",
        "ask_again": "Sorry, I need a whole number for your pain. What number is it, from 0 (none) to 10 (worst)?",
        "type": "whole number", "min": 0, "max": 10,
        "ai_rule": "Pain number. The patient must give the number, or clearly say they have no pain (0). Words "
                   "such as 'bad' or 'same as yesterday' are unclear. Copy a number that is off the scale as it is.",
    },
    "sleep_hours": {
        "label": "Sleep",
        "question": "How many hours did you sleep last night?",
        "ask_again": "Sorry, I didn't quite get that. About how many hours did you sleep? For example, 7 or 7.5.",
        "type": "number", "min": 0, "max": 24,
        "ai_rule": "Hours slept. Work it out from bed and wake times if given, and take away time awake in the "
                   "night. If there is no number and no times, it is unclear.",
    },
    "symptoms": {
        "label": "Symptoms",
        "question": "Do you have any symptoms today? Tell me in your own words.",
        "ask_again": "Sorry, I didn't quite get that. What symptoms do you have today? If you have none, type \"none\".",
        "type": "words",
        "ai_rule": "Symptoms. Put the patient's exact words in quotes, copying the whole statement about how they "
                   "feel, including words like 'My' or 'Just'. Leave out questions, greetings and thanks. "
                   "If they plainly have none ('no', 'none'), use status 'none'. "
                   "'Nothing new' may mean old symptoms continue, so it is answered: quote it.",
    },
}


def quotes_are_real(quotes, reply):
    """True if every quote really appears in what the patient typed."""
    return bool(quotes) and all(simplify(q) and simplify(q) in simplify(reply) for q in quotes)


def check_value(field, value, quotes, reply):
    """Return (ok, value). Code decides here whether the AI's value may go in the record."""
    rule = FIELDS[field]
    if not quotes_are_real(quotes, reply):
        return False, None
    if rule["type"] == "words":
        return True, "; ".join(q.strip().rstrip(".!,;") for q in quotes)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False, None
    if not rule["min"] <= value <= rule["max"]:
        return False, None
    if value == int(value):
        return True, int(value)
    if rule["type"] == "whole number":
        return False, None
    return True, round(value, 2)


def describe(field, value):
    """How a value looks in the summary."""
    if value is None:
        return "Nothing recorded"
    if field == "mood":
        return f"{MOODS[value]} ({value} out of 5)"
    if field == "pain":
        return f"{value} out of 10"
    if field == "sleep_hours":
        return f"{value} hour" + ("" if value == 1 else "s")
    return str(value)
