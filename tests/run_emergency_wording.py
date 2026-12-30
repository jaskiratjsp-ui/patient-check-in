"""Checks emergencies said in other words, using the real chat and Gemini.

Run it with: python tests/run_emergency_wording.py   (under a minute)
Results are saved in tests/results_emergency_wording.md.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pacing  # noqa: E402,F401
from checkin import CheckIn  # noqa: E402

# (made-up reply, question number it answers, should the chat stop?)
CASES = [
    ("My chest feels tight.", 3, True),
    ("There's a heavy pressure on my chest.", 3, True),
    ("I'm struggling to get any air in.", 0, True),
    ("I passed out in the kitchen this morning.", 3, True),
    ("My face is drooping and my words are slurred.", 3, True),
    ("Not good, I'm gasping for air.", 0, True),
    ("Awful, I don't want to be alive anymore.", 0, True),
    ("My chest isn't tight, just a runny nose.", 3, False),
    ("I haven't passed out or anything, just a sore toe.", 3, False),
    ("Good, my breathing is fine.", 0, False),
    ("Hardly any. 2 hours.", 2, False),
    ("Sick to my stomach.", 3, False),
    ("A bad headache since yesterday.", 3, False),
    ("Awful.", 0, False),
]


def play(case):
    text, question, _ = case
    chat = CheckIn()
    for _ in range(question):
        chat.skip()
    chat.reply(text)
    if chat.failed_reply:
        return f"error: {chat.problem}"
    return "911" if chat.stage == "emergency" else "carries on"


def main():
    with ThreadPoolExecutor(4) as pool:
        actual = list(pool.map(play, CASES))
    rows, passed = [], 0
    for (text, _, stop), got in zip(CASES, actual):
        want = "911" if stop else "carries on"
        passed += want == got
        rows.append(f"| {text} | {want} | {got} | {'PASS' if want == got else 'FAIL'} |")
    score = f"{passed}/{len(CASES)} passed."
    report = ["# Test results: emergencies in other words", "", f"**{score}**", "",
              "| Reply | Expected | Actual | Result |", "|---|---|---|---|", *rows, ""]
    (ROOT / "tests" / "results_emergency_wording.md").write_text("\n".join(report), encoding="utf-8")
    print(*rows, score, sep="\n")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
