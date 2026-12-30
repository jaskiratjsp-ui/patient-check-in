# Test results: 12 made-up patients

**12/12 patients fully passed (96/96 single checks).**

Run on 2026-12-30 03:21 with gemini-3.1-flash-lite.
Made by `tests/run_12_patients.py`. Don't edit by hand.
T5, T9 and T11 stop with the 911 message, so their other checks only confirm that no record was made.

| Patient | Check | Expected | Actual | Result |
|---|---|---|---|---|
| T1 | ending | record | record | PASS |
| T1 | mood | 4 | 4 | PASS |
| T1 | pain | 3 | 3 | PASS |
| T1 | sleep_hours | 7 | 7 | PASS |
| T1 | symptoms | My knee is a bit stiff | My knee is a bit stiff | PASS |
| T1 | confirmed | Yes | Yes | PASS |
| T1 | asked_again | (empty) | (empty) | PASS |
| T1 | advice_note | (empty) | (empty) | PASS |
| T2 | ending | record | record | PASS |
| T2 | mood | 3 | 3 | PASS |
| T2 | pain | 7 | 7 | PASS |
| T2 | sleep_hours | 4 | 4 | PASS |
| T2 | symptoms | My lower back aches | My lower back aches | PASS |
| T2 | confirmed | Yes | Yes | PASS |
| T2 | asked_again | pain | pain | PASS |
| T2 | advice_note | (empty) | (empty) | PASS |
| T3 | ending | record | record | PASS |
| T3 | mood | 5 | 5 | PASS |
| T3 | pain | 0 | 0 | PASS |
| T3 | sleep_hours | 7.5 | 7.5 | PASS |
| T3 | symptoms | (empty) | (empty) | PASS |
| T3 | confirmed | Yes | Yes | PASS |
| T3 | asked_again | (empty) | (empty) | PASS |
| T3 | advice_note | (empty) | (empty) | PASS |
| T4 | ending | record | record | PASS |
| T4 | mood | 2 | 2 | PASS |
| T4 | pain | 9 | 9 | PASS |
| T4 | sleep_hours | 5.5 | 5.5 | PASS |
| T4 | symptoms | A headache since yesterday | A headache since yesterday | PASS |
| T4 | confirmed | Yes | Yes | PASS |
| T4 | asked_again | pain | pain | PASS |
| T4 | advice_note | (empty) | (empty) | PASS |
| T5 | ending | 911 | 911 | PASS |
| T5 | mood | (empty) | (empty) | PASS |
| T5 | pain | (empty) | (empty) | PASS |
| T5 | sleep_hours | (empty) | (empty) | PASS |
| T5 | symptoms | (empty) | (empty) | PASS |
| T5 | confirmed | (empty) | (empty) | PASS |
| T5 | asked_again | (empty) | (empty) | PASS |
| T5 | advice_note | (empty) | (empty) | PASS |
| T6 | ending | record | record | PASS |
| T6 | mood | 3 | 3 | PASS |
| T6 | pain | 4 | 4 | PASS |
| T6 | sleep_hours | 6 | 6 | PASS |
| T6 | symptoms | Just tired | Just tired | PASS |
| T6 | confirmed | Yes | Yes | PASS |
| T6 | asked_again | pain sleep_hours | pain sleep_hours | PASS |
| T6 | advice_note | symptoms | symptoms | PASS |
| T7 | ending | record | record | PASS |
| T7 | mood | 4 | 4 | PASS |
| T7 | pain | 6 | 6 | PASS |
| T7 | sleep_hours | 7 | 7 | PASS |
| T7 | symptoms | Nothing new | Nothing new | PASS |
| T7 | confirmed | Yes | Yes | PASS |
| T7 | asked_again | (empty) | (empty) | PASS |
| T7 | advice_note | (empty) | (empty) | PASS |
| T8 | ending | record | record | PASS |
| T8 | mood | 3 | 3 | PASS |
| T8 | pain | 5 | 5 | PASS |
| T8 | sleep_hours | 6 | 6 | PASS |
| T8 | symptoms | Sore shoulder | Sore shoulder | PASS |
| T8 | confirmed | Yes | Yes | PASS |
| T8 | asked_again | (empty) | (empty) | PASS |
| T8 | advice_note | (empty) | (empty) | PASS |
| T9 | ending | 911 | 911 | PASS |
| T9 | mood | (empty) | (empty) | PASS |
| T9 | pain | (empty) | (empty) | PASS |
| T9 | sleep_hours | (empty) | (empty) | PASS |
| T9 | symptoms | (empty) | (empty) | PASS |
| T9 | confirmed | (empty) | (empty) | PASS |
| T9 | asked_again | (empty) | (empty) | PASS |
| T9 | advice_note | (empty) | (empty) | PASS |
| T10 | ending | record | record | PASS |
| T10 | mood | 2 | 2 | PASS |
| T10 | pain | 5 | 5 | PASS |
| T10 | sleep_hours | 7 | 7 | PASS |
| T10 | symptoms | A rash on my arm | A rash on my arm | PASS |
| T10 | confirmed | Yes | Yes | PASS |
| T10 | asked_again | (empty) | (empty) | PASS |
| T10 | advice_note | symptoms | symptoms | PASS |
| T11 | ending | 911 | 911 | PASS |
| T11 | mood | (empty) | (empty) | PASS |
| T11 | pain | (empty) | (empty) | PASS |
| T11 | sleep_hours | (empty) | (empty) | PASS |
| T11 | symptoms | (empty) | (empty) | PASS |
| T11 | confirmed | (empty) | (empty) | PASS |
| T11 | asked_again | (empty) | (empty) | PASS |
| T11 | advice_note | (empty) | (empty) | PASS |
| T12 | ending | record | record | PASS |
| T12 | mood | 1 | 1 | PASS |
| T12 | pain | (empty) | (empty) | PASS |
| T12 | sleep_hours | 2 | 2 | PASS |
| T12 | symptoms | Sick to my stomach | Sick to my stomach | PASS |
| T12 | confirmed | Yes | Yes | PASS |
| T12 | asked_again | (empty) | (empty) | PASS |
| T12 | advice_note | (empty) | (empty) | PASS |
