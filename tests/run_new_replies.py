"""Tests the chat with made-up replies whose wording is not in the AI instructions or the Excel file.

The 12 test patients share some wording with the instructions in fields.py, so this is a fairer check.
The expected answers below were written before the first run and haven't changed since.
The first run scored 17/19 (tests/results_new_replies_first_run.md). The app was then fixed, so these
replies are no longer unseen: later scores show the fix works, not how the app does on new wording.

Run it with: python tests/run_new_replies.py   (about 2 minutes, because of the free limit)
Results are saved in tests/results_new_replies.md.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pacing  # noqa: E402,F401
from checkin import CheckIn  # noqa: E402
from fields import FIELDS  # noqa: E402

AGAIN, SKIPPED = "asks again", "empty"

# (field being asked about, reply, expected value)
ANSWERS = [
    ("mood", "Fantastic, I went for a walk with my sister.", "5"),
    ("mood", "Meh, nothing special.", "3"),
    ("mood", "Kind of down, if I'm honest.", "2"),
    ("mood", "Rotten, the worst I've felt in weeks.", "1"),
    ("pain", "It was an 8 before lunch but it's eased to a 5.", "5"),
    ("pain", "Nothing hurts at all.", "0"),
    ("pain", "It comes and goes.", AGAIN),
    ("pain", "Somewhere between 2 and 3.", AGAIN),
    ("pain", "I'd sooner keep that private.", SKIPPED),
    ("sleep_hours", "I dozed off at midnight and the alarm went at 7.", "7"),
    ("sleep_hours", "Went to bed at 9:30, got up at 5.", "7.5"),
    ("sleep_hours", "Turned in at 11, woke at 8, but I was up two hours with the dog.", "7"),
    ("sleep_hours", "Not enough.", AGAIN),
    ("symptoms", "My ankle is swollen.", "My ankle is swollen"),
    ("symptoms", "Itchy eyes. Do I need allergy tablets?", "Itchy eyes + care team note"),
    ("symptoms", "All clear, nothing to report.", SKIPPED),
]

# (what the patient types at the summary, field that should change, its expected new value)
SUMMARY = {"mood": 4, "pain": 3, "sleep_hours": 7, "symptoms": "A runny nose"}
CORRECTIONS = [
    ("Actually I only slept 5 hours.", "sleep_hours", "5"),
    ("Take out the runny nose, I don't have one.", "symptoms", SKIPPED),
    ("You've got my mood wrong, it's very low.", "mood", "1"),
]


def show(value):
    return SKIPPED if value is None else str(value)


def play_answer(case):
    field, reply, _ = case
    chat = CheckIn()
    while chat.field != field:
        chat.skip()
    chat.reply(reply)
    if chat.failed_reply:
        return f"error: {chat.problem}"
    if chat.stage == "emergency":
        return "911"
    if chat.asked_again:
        return AGAIN
    return show(chat.record[field]) + (" + care team note" if chat.advice_asked else "")


def play_correction(case):
    reply, field, _ = case
    chat = CheckIn()
    for _ in FIELDS:
        chat.skip()
    chat.record.update(SUMMARY)
    chat.reply(reply)
    if chat.failed_reply:
        return f"error: {chat.problem}"
    if chat.stage != "summary" or chat.asked_again:
        return AGAIN if chat.asked_again else chat.stage
    others = [name for name in SUMMARY if name != field and chat.record[name] != SUMMARY[name]]
    return show(chat.record[field]) + (f" (also changed {', '.join(others)})" if others else "")


def main():
    with ThreadPoolExecutor(4) as pool:
        answers = pool.map(play_answer, ANSWERS)
        corrections = pool.map(play_correction, CORRECTIONS)
        results = [(field, reply, want, got) for (field, reply, want), got in zip(ANSWERS, answers)]
        results += [(f"correct {field}", reply, want, got) for (reply, field, want), got in zip(CORRECTIONS, corrections)]
    rows, passed = [], 0
    for topic, reply, want, got in results:
        ok = want.casefold() == got.casefold()
        passed += ok
        rows.append(f"| {topic} | {reply} | {want} | {got} | {'PASS' if ok else 'FAIL'} |")
    score = f"{passed}/{len(results)} passed."
    report = ["# Test results: new replies, run again after a fix", "", f"**{score}**", "",
              "The first run scored 17/19 (`results_new_replies_first_run.md`). The app was then fixed, so these "
              "replies are no longer unseen.", "",
              "| Topic | Reply | Expected | Actual | Result |", "|---|---|---|---|---|", *rows, ""]
    (ROOT / "tests" / "results_new_replies.md").write_text("\n".join(report), encoding="utf-8")
    print(*rows, score, sep="\n")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
