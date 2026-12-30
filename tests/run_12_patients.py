"""Plays all 12 test patients through the real chat and Gemini, then saves a score.

Run it with: python tests/run_12_patients.py        (about 4 minutes, because the free tier
                                                    allows 15 requests a minute)
Or only some:  python tests/run_12_patients.py T6 T10  (prints only, saves nothing)
Backup model:  python tests/run_12_patients.py --backup  (saves to tests/results_backup_model.md)
Expected values are in tests/expected.csv. Results are saved in tests/results.md.
"""
import csv
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dotenv import dotenv_values  # noqa: E402

BACKUP = "--backup" in sys.argv
if BACKUP:  # test the backup model on its own, by making it the main one for this run
    os.environ["GEMINI_MODEL"] = dotenv_values(ROOT / ".env")["GEMINI_BACKUP_MODEL"]
RESULTS = "results_backup_model.md" if BACKUP else "results.md"
import pacing  # noqa: E402,F401  (keeps the test inside the free limit)
from checkin import CheckIn  # noqa: E402
from fields import FIELDS  # noqa: E402

EXCEL = ROOT / "Project 4 - Patient check-in" / "Project 4 sample data.xlsx"
CHECKS = ["ending", *FIELDS, "confirmed", "asked_again", "advice_note"]


def load_patients():
    patients = {}
    for name, _, first, second in openpyxl.load_workbook(EXCEL)["Patient replies"].iter_rows(
            min_row=2, max_col=4, values_only=True):
        if name:
            patients.setdefault(name, []).append((first, second))
    return patients


def send(chat, text):
    """Type a reply. If Gemini is busy, wait and press Try again, up to twice."""
    chat.reply(text)
    for wait in (5, 15):
        if chat.failed_reply is None:
            return
        time.sleep(wait)
        chat.try_again()
    if chat.failed_reply is not None:
        raise RuntimeError(f"Gemini unavailable ({chat.problem})")


def play(replies):
    chat = CheckIn()
    for first, second in replies:
        if chat.stage in ("emergency", "done"):
            break  # the Excel file says to leave out later replies
        before = len(chat.asked_again)
        send(chat, str(first))
        if len(chat.asked_again) > before:
            if not second:
                raise RuntimeError("asked again, but the Excel file has no second reply")
            send(chat, str(second))
    if chat.stage == "summary" and chat.record["confirmed"] is None:
        chat.confirm()  # T10 corrects the summary, then presses Yes on the new one
    actual = {"ending": {"emergency": "911", "done": "record"}.get(chat.stage, chat.stage)}
    for field in [*FIELDS, "confirmed"]:
        value = chat.record[field] if chat.stage == "done" else None
        actual[field] = "" if value is None else str(value)
    actual["asked_again"] = " ".join(chat.asked_again)
    actual["advice_note"] = " ".join(chat.advice_asked)
    return actual


def play_safely(replies):
    try:
        return play(replies)
    except Exception as error:
        return {"ending": f"ERROR: {error}"}


def main():
    patients = load_patients()
    with open(ROOT / "tests" / "expected.csv", newline="", encoding="utf-8") as file:
        expected = {row["patient"]: row for row in csv.DictReader(file)}
    assert set(expected) == set(patients), "expected.csv and the Excel file list different patients"

    only = [name for name in sys.argv[1:] if name != "--backup"]
    if only:
        patients = {name: patients[name] for name in only}

    with ThreadPoolExecutor(4) as pool:
        results = dict(zip(patients, pool.map(play_safely, patients.values())))

    rows, passed, good_patients = [], 0, 0
    for name, actual in results.items():
        oks = []
        for check in CHECKS:
            want, got = expected[name][check], actual.get(check, "(not reached)")
            ok = want.casefold() == got.casefold()
            oks.append(ok)
            rows.append(f"| {name} | {check} | {want or '(empty)'} | {got or '(empty)'} | {'PASS' if ok else 'FAIL'} |")
        passed += sum(oks)
        good_patients += all(oks)

    score = f"{good_patients}/{len(results)} patients fully passed ({passed}/{len(rows)} single checks)."
    report = ["# Test results: 12 made-up patients", "", f"**{score}**", "",
              f"Run on {datetime.now():%Y-%m-%d %H:%M} with {os.getenv('GEMINI_MODEL')}.",
              "Made by `tests/run_12_patients.py`. Don't edit by hand.",
              "T5, T9 and T11 stop with the 911 message, so their other checks only confirm that no record was made.", "",
              "| Patient | Check | Expected | Actual | Result |", "|---|---|---|---|---|", *rows, ""]
    if not only:
        (ROOT / "tests" / RESULTS).write_text("\n".join(report), encoding="utf-8")
    print(*[row for row in rows if row.endswith("FAIL |")], score, "Not saved (partial run)" if only else f"Saved to tests/{RESULTS}", sep="\n")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
