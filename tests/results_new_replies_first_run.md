# Test results: new replies, first run, before the fix

**17/19 passed.**

| Topic | Reply | Expected | Actual | Result |
|---|---|---|---|---|
| mood | Fantastic, I went for a walk with my sister. | 5 | 5 | PASS |
| mood | Meh, nothing special. | 3 | 3 | PASS |
| mood | Kind of down, if I'm honest. | 2 | 2 | PASS |
| mood | Rotten, the worst I've felt in weeks. | 1 | 1 | PASS |
| pain | It was an 8 before lunch but it's eased to a 5. | 5 | 5 | PASS |
| pain | Nothing hurts at all. | 0 | asks again | FAIL |
| pain | It comes and goes. | asks again | asks again | PASS |
| pain | Somewhere between 2 and 3. | asks again | asks again | PASS |
| pain | I'd sooner keep that private. | empty | empty | PASS |
| sleep_hours | I dozed off at midnight and the alarm went at 7. | 7 | 7 | PASS |
| sleep_hours | Went to bed at 9:30, got up at 5. | 7.5 | 7.5 | PASS |
| sleep_hours | Turned in at 11, woke at 8, but I was up two hours with the dog. | 7 | 7 | PASS |
| sleep_hours | Not enough. | asks again | asks again | PASS |
| symptoms | My ankle is swollen. | My ankle is swollen | My ankle is swollen | PASS |
| symptoms | Itchy eyes. Do I need allergy tablets? | Itchy eyes + care team note | Itchy eyes + care team note | PASS |
| symptoms | All clear, nothing to report. | empty | empty | PASS |
| correct sleep_hours | Actually I only slept 5 hours. | 5 | 5 | PASS |
| correct symptoms | Take out the runny nose, I don't have one. | empty | error: gemini-3.5-flash-lite: APITimeoutError | FAIL |
| correct mood | You've got my mood wrong, it's very low. | 1 | 1 | PASS |
