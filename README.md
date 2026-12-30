# Patient check-in

A short daily chat that asks a patient about mood, pain, sleep and symptoms. AI turns the replies into a record for the care team, and the patient checks it before it's final.

> Hackathon prototype. Not a medical device. It gives no medical advice and uses made-up data only.

**All data here is made up.** No real patient is described. Never type real health information, including your own: on the free tier, Google may use what you type to improve its products.

## How to start it (Mac)

You need Python 3.11 or newer (made and tested with 3.13).

1. Download the project: on its GitHub page, press **Code**, then **Download ZIP**, and double-click the file to unzip it.
2. Open the **Terminal** app.
3. Type `cd ` (with a space after it), drag this project's folder onto the Terminal window, and press Return.
4. Make a private space for the app's tools:
   ```
   python3 -m venv .venv
   ```
5. Install the tools:
   ```
   .venv/bin/pip install -r requirements.txt
   ```
6. Make your private settings file:
   ```
   cp .env.example .env
   ```
7. Get a free Gemini key at <https://aistudio.google.com/apikey>.
8. Open the new file with `open -e .env`. Paste your key right after `GEMINI_API_KEY=`, save, and close. Only put the key in `.env`, never in `.env.example`. Git ignores `.env`.
9. Start the app:
   ```
   .venv/bin/streamlit run app.py
   ```
   If it asks for an email, press Return to skip. Your browser opens the chat.
10. To stop the app, press Control and C in Terminal.

Next time, you only need steps 2, 3 and 9.

## Voice mode (optional)

Turn on **Voice mode**, on the start page or at the bottom of the chat. Typing still works.

1. The browser reads each question aloud. In Chrome it uses the Google US English voice. If that isn't available, it uses the best installed English voice, or the browser's default. Press **Hear it again** to repeat it.
2. Tap the microphone, allow it if the browser asks, speak, and tap again to stop.
3. Gemini writes down what you said. Code checks those words for the emergency phrases right away, before any other AI call. If one is there, the chat stops and the fixed 911 message is shown and read aloud.
4. Otherwise your words appear on screen. Press **Send** if they're right, or **Try again** to record again.

Only fixed text from the code is read aloud, never anything the AI wrote. In Chrome, that fixed text goes to Google to be spoken. It never includes the patient's words. The app doesn't save recordings. They stay in memory while they're used, and go to Google to be written down.

## How it works

1. The chat asks one question at a time. Each one can be skipped. Pain also has big 0 to 10 buttons; tapping one is the same as typing the number.
2. **Safety check, in code.** Every typed reply is checked for "chest pain", "can't breathe" and "fainted" before any AI is used. Capitals, apostrophes, spacing and punctuation don't matter, and "cannot breathe" counts too. If one is there, the chat stops and shows a fixed message to call 911. This happens even for "No chest pain today".
3. **Clear, simple replies are read by code**, such as "3", "about seven hours", "yes" or "no". It's instant. The whole reply has to match; anything else goes to AI.
4. **AI reads the rest.** Gemini returns only field values, and the exact words they came from.
5. **Code checks the AI.** It checks types and ranges, and that the quoted words really are in the reply. If anything is unclear, the chat asks again. A skipped question stays empty.
6. The patient sees a summary, can correct it, and confirms it. Then the final record appears.

Everything the chat says is fixed text in the code. The AI never writes to the patient, so it can't give medical advice. Medical questions get "Please ask your care team".

**Extra:** Gemini also looks for an emergency said in other words, such as "my chest feels tight", and the same fixed 911 message appears. Clear negatives, such as "my chest isn't tight", don't set it off.

| File | What it does |
|---|---|
| `app.py` | The web page |
| `style.css` | How the page looks |
| `checkin.py` | The steps of the chat |
| `fields.py` | The questions, and the rules for each field |
| `safety.py` | The emergency phrases and the 911 message |
| `voice.py` | Checks recordings and reads fixed text aloud |
| `quick.py` | Reads clear, simple replies without AI |
| `gemini_reader.py` | The only file that talks to Gemini |

To add a question, add a block to `FIELDS` in `fields.py`.

## Tests

| Command | What it checks |
|---|---|
| `.venv/bin/python -m unittest discover tests` | The code rules, without AI (a second) |
| `.venv/bin/python tests/run_12_patients.py` | All 12 patients from the Excel file, with real AI (about 4 minutes) |
| `.venv/bin/python tests/run_12_patients.py --backup` | The same 12 patients, on the backup model |
| `.venv/bin/python tests/run_emergency_wording.py` | Emergencies said in other words, with real AI (under a minute) |
| `.venv/bin/python tests/run_voice.py` | Voice mode with a Mac computer voice and real AI (Mac only, under a minute) |
| `.venv/bin/python tests/run_speed.py` | How long voice mode takes, in two parts (Mac only, under a minute) |
| `.venv/bin/python tests/run_new_replies.py` | 19 extra replies I wrote, with real AI (about 2 minutes). No longer unseen, see below |

The AI instructions in `fields.py` and `gemini_reader.py` share some wording with the 12 test patients, such as "nothing new". They are general rules, and no answer is tied to a patient, but it could make that score look better than it would on new wording. The new-replies test was written to check that.

**New replies: 17/19 on the first run, 19/19 after fixing.** The expected answers were written before the first run and haven't changed. Two replies failed at first:

- "Nothing hurts at all." should have recorded pain 0, but the app asked again. The AI had understood it; the app's code turned its answer down. That is now fixed.
- "Take out the runny nose, I don't have one." got no answer from the AI within 12 seconds. The test turns the backup model off; the app itself would have tried it. Nothing was changed for this one. It was answered in time on the second run, but a slow reply could happen again.

Because the app was fixed using these replies, they are no longer unseen. The 19/19 shows the fix works. The first score, 17/19, is the fairer guide to how the app does on new wording. Both runs are saved in `tests`.

Wait a minute between the real-AI tests, because of the free limit.

Expected values are in `tests/expected.csv`. Scores are saved in the `tests/results` files.

## What doesn't work yet

- **Records aren't sent or stored.** They vanish when the page closes, unless you press "Save this record".
- **After an emergency stop, no record is made and nobody is told.** The chat can't call for help.
- **Emergencies in other words can be missed.** This part relies on AI, so it can be wrong either way, and it doesn't work when Gemini is down. The three required phrases don't rely on AI.
- **Text that isn't sent isn't checked.** If someone types an emergency phrase but presses "Yes, that's right" or "Skip this question" instead of "Send", the app never sees it.
- **In voice mode, an emergency in other words is only caught after Send.** The required phrases are caught as soon as the words are written down.
- **Code doesn't compare the AI's number with the words it quotes.** It checks the range, and that the quoted words were really said. The patient's check of the summary covers the rest.
- **Misspelled emergency phrases**, such as "chest pian", are left to the AI too.
- **AI can still misread a reply**, especially mood. The patient's check of the summary is the safeguard.
- **The free tier has limits:** 15 requests a minute and 500 a day for the main model when we tested. The day resets at midnight Pacific time. Running all the tests once uses about 85 requests, plus about 30 on the backup model, which has its own limit. If Gemini is busy, the app tries a backup model, then asks the patient to try again.
- **"No symptoms" and a skipped question look the same** in the record: both are empty, as the Record tab asks.
- **Voice mode can mishear.** The emergency check only sees the words Gemini wrote down, so a misheard "chest pain" could be missed. The patient should read the words before pressing Send.
- **Replies are sometimes slow.** Most take about a second, but at busy times Google can take 5 to 8. We tried sending a second request when the first was slow, but it used far more of the free limit for little gain, so we took it out.
- **Voice mode uses more AI requests:** one to write down each answer, and one more to read it if it isn't simple, so it reaches the free limit sooner. Silent recordings and ones over 60 seconds are turned away without using a request.
- **The summary's details aren't read aloud**, because the symptoms come from words the AI wrote down. The patient has to read them, so voice mode doesn't fully work for someone who can't see the screen.
- **Voice mode depends on the browser.** The voice differs between browsers and computers, and some have none. Chrome's Google voice needs the internet; without it, an installed voice is used. The microphone only works on this computer (`localhost`) or a secure `https` address, so not on a phone opening the app over home Wi-Fi. It's English only, and was tested in Chrome with a computer voice, not real patients.
- No sign-in, other languages or memory of past days. It hasn't been tested with real patients or screen readers.

## AI tools and ready-made code used

- In the tool: Google Gemini reads the replies and writes down recordings (`gemini-3.5-flash-lite`, with `gemini-3.1-flash-lite` as backup).
- To build it: Claude Code wrote the code and tests from my instructions, using its frontend-design add-on for the look.
- Claude (chat) for planning, writing my prompts, reviewing screenshots and an early browser test.
- Ready-made code: Streamlit, google-genai, python-dotenv and openpyxl. The font is Public Sans, loaded from Google Fonts; without internet, a standard font is used.
