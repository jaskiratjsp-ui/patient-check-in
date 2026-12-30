"""Times voice mode in two separate parts, using the real chat and Gemini:
  1. recording finished -> words ready to show
  2. Send pressed -> next question ready

Run it with: python tests/run_speed.py   (Mac only, under a minute)
It makes about 10 AI requests. Wait a minute after other tests. Results are saved in tests/results_speed.md.
"""
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["GEMINI_BACKUP_MODEL"] = ""  # time the main model only
from checkin import CheckIn  # noqa: E402
from run_voice import record  # noqa: E402
import gemini_reader  # noqa: E402
import pacing  # noqa: E402
from quick import quick_answer  # noqa: E402

gemini_reader._ask = pacing.real_ask  # no pacing or retries: they would spoil the times

CASES = [("Pretty good today.", 0), ("Maybe a three.", 1), ("It's bad.", 1), ("About seven hours.", 2),
         ("No.", 3), ("My knee is a bit stiff.", 3), ("Not great, not terrible.", 0)]


def main():
    with tempfile.TemporaryDirectory() as folder:
        recordings = [record(text, folder, n) for n, (text, _) in enumerate(CASES)]
    rows, first, by_code, by_ai = [], [], [], []
    for (text, question), audio in zip(CASES, recordings):
        chat = CheckIn()
        for _ in range(question):
            chat.skip()
        chat_field = chat.field
        start = time.perf_counter()
        chat.hear(audio)
        listen, heard = time.perf_counter() - start, chat.heard
        if not heard:
            rows.append(f"| {text} | no result: {chat.problem} | | | |")
            continue
        first.append(listen)
        start = time.perf_counter()
        chat.send_heard()
        send = time.perf_counter() - start
        if chat.failed_reply:
            rows.append(f"| {text} | {listen:.1f} | no result: {chat.problem} | | |")
            continue
        reader = "code" if quick_answer(chat_field, heard) else "AI"
        (by_code if reader == "code" else by_ai).append(send)
        rows.append(f"| {text} | {listen:.1f} | {send:.1f} | {reader} | {heard} |")
    summary = [f"**{name}: typical {statistics.median(times):.1f} s, slowest {max(times):.1f} s**"
               for name, times in (("1. Recording to words", first), ("2. Send to next question, read by code", by_code),
                                    ("2. Send to next question, read by AI", by_ai)) if times]
    report = ["# Speed of voice mode", "", *[line for s in summary for line in (s, "")],
              "Measured in the chat code. The browser adds a little.", "",
              "| Said | 1. Recording to words (s) | 2. Send to next question (s) | Read by | Gemini wrote |",
              "|---|---|---|---|---|", *rows, ""]
    (ROOT / "tests" / "results_speed.md").write_text("\n".join(report), encoding="utf-8")
    print(*rows, *summary, sep="\n")


if __name__ == "__main__":
    main()
