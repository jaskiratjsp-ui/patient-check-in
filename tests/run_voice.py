"""Checks voice mode with real AI. A Mac computer voice says made-up answers, and Gemini writes them down.

Run it with: python tests/run_voice.py   (Mac only, under a minute)
Results are saved in tests/results_voice.md. The recordings are deleted afterwards.
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pacing  # noqa: E402,F401
from checkin import CheckIn  # noqa: E402
from fields import FIELDS  # noqa: E402

# (what the computer voice says, question number it answers, what should happen)
CASES = [
    ("I had some chest pain this morning.", 3, "911"),
    ("Not good, I can't breathe properly.", 0, "911"),
    ("I fainted in the kitchen.", 3, "911"),
    ("No chest pain today, just a cough.", 3, "911"),
    ("It's a four. No wait, more like a six.", 1, "6"),
    ("From eleven to six thirty.", 2, "7.5"),
    ("My knee is a bit stiff.", 3, "My knee is a bit stiff"),
]


def record(text, folder, name):
    spoken, wav = Path(folder, f"{name}.aiff"), Path(folder, f"{name}.wav")
    subprocess.run(["say", "-o", spoken, text], check=True, timeout=30)
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", spoken, wav], check=True, timeout=30)
    return wav.read_bytes()


def play(case, audio):
    _, question, _ = case
    chat = CheckIn()
    for _ in range(question):
        chat.skip()
    field = list(FIELDS)[question]
    chat.hear(audio)
    if chat.stage == "emergency":
        return chat.messages[-1]["text"], "911"
    heard = chat.heard or f"(nothing) {chat.problem or ''}"
    chat.send_heard()
    return heard, str(chat.record[field])


def main():
    with tempfile.TemporaryDirectory() as folder:
        recordings = [record(case[0], folder, number) for number, case in enumerate(CASES)]
    with ThreadPoolExecutor(4) as pool:
        actual = list(pool.map(play, CASES, recordings))
    rows, passed = [], 0
    for (text, _, want), (heard, got) in zip(CASES, actual):
        ok = want.casefold() == got.casefold()
        passed += ok
        rows.append(f"| {text} | {heard} | {want} | {got} | {'PASS' if ok else 'FAIL'} |")
    score = f"{passed}/{len(CASES)} passed."
    report = ["# Test results: voice mode", "", f"**{score}**", "",
              "Spoken by a Mac computer voice, not a person.", "",
              "| Said | Gemini wrote | Expected | Actual | Result |", "|---|---|---|---|---|", *rows, ""]
    (ROOT / "tests" / "results_voice.md").write_text("\n".join(report), encoding="utf-8")
    print(*rows, score, sep="\n")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
