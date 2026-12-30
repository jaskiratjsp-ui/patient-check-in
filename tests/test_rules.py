"""Quick checks of the code rules. No AI and no internet. Run: python -m unittest discover tests"""
import array
import io
import sys
import time
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import checkin  # noqa: E402
import gemini_reader  # noqa: E402
from fields import check_value  # noqa: E402
from gemini_reader import AIUnavailable  # noqa: E402
from quick import quick_answer, quick_summary_answer  # noqa: E402
from safety import EMERGENCY_ALOUD, has_emergency_phrase  # noqa: E402


def answer(value=None, quotes=(), status="answered", advice=False, **more):
    return {"status": status, "value": value, "quotes": list(quotes), "asks_advice": advice, "emergency": False, **more}


class FakeReader:
    """Stands in for Gemini. Gives back prepared answers and counts calls."""
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), 0

    def _next(self, *_):
        self.calls += 1
        result = self.answers.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    read_answer = read_correction = transcribe = _next


def recording(loudness=5000, seconds=1):
    """A made-up WAV recording: a plain buzz."""
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(array.array("h", [loudness, -loudness] * (8000 * seconds)).tobytes())
    return file.getvalue()


def at_summary(*answers):
    chat = checkin.CheckIn(FakeReader(*answers))
    for _ in range(4):
        chat.skip()
    return chat


class Safety(unittest.TestCase):
    def test_phrases(self):
        for text in ["CHEST PAIN", "chest  pains", "chest-pain", "I can't breathe", "I can’t breathe", "I CANT BREATHE",
                     "can`t\nbreathe", "I fainted", "No chest pain today", "I can´t breathe", "I can＇t breathe", "I canʼt breathe",
                     "can t breathe", "cannot breathe", "can not breathe", "chest, pain", "chest/pain", "chest... pain",
                     "chestpain", "chest\u200b pain", "ch\u00adest pain", "**chest** _pain_", "I faint\u200bed"]:
            self.assertTrue(has_emergency_phrase(text), text)
        for text in ["my knee hurts", "I feel faint", "pain in my chest", "", "A rash on my chest. Pain is 3.",
                     "I can breathe fine", "my chest isn't tight"]:
            self.assertFalse(has_emergency_phrase(text), text)

    def test_accent_key_apostrophe_stops_everywhere(self):
        typed = checkin.CheckIn(FakeReader())
        typed.reply("I can´t breathe")
        spoken = checkin.CheckIn(FakeReader("I can´t breathe"))
        spoken.hear(recording())
        correction = at_summary()
        correction.reply("I can´t breathe")
        for chat, calls in [(typed, 0), (spoken, 1), (correction, 0)]:  # the 1 is writing down the recording
            self.assertEqual((chat.stage, chat.reader.calls), ("emergency", calls))

    def test_stops_before_ai_at_every_step(self):
        for step in range(5):
            chat = checkin.CheckIn(FakeReader())
            for _ in range(step):
                chat.skip()
            chat.reply("Yes, but I Can’t Breathe")
            self.assertEqual((chat.stage, chat.reader.calls), ("emergency", 0))
            chat.reply("hello")
            chat.confirm()
            self.assertEqual((chat.stage, chat.reader.calls), ("emergency", 0))


class Values(unittest.TestCase):
    def test_ranges_and_types(self):
        good = [("mood", 1), ("mood", 5), ("pain", 0), ("pain", 10), ("sleep_hours", 7.5), ("sleep_hours", 24)]
        bad = [("mood", 0), ("mood", 6), ("pain", -1), ("pain", 12), ("pain", 3.5), ("sleep_hours", 25),
               ("pain", None), ("pain", "3"), ("pain", True), ("sleep_hours", float("nan"))]
        for field, value in good:
            self.assertEqual(check_value(field, value, ["x"], "x"), (True, value))
        for field, value in bad:
            self.assertFalse(check_value(field, value, ["x"], "x")[0], (field, value))

    def test_quotes_must_be_the_patients_words(self):
        self.assertFalse(check_value("symptoms", None, ["migraine"], "my head hurts")[0])
        self.assertFalse(check_value("pain", 5, [], "it hurts")[0])


class Flow(unittest.TestCase):
    def test_off_scale_asks_again(self):
        chat = checkin.CheckIn(FakeReader(answer(12, ["a good 12"])))
        chat.skip()
        chat.reply("a good 12")  # read by AI
        self.assertEqual((chat.field, chat.record["pain"]), ("pain", None))
        chat = checkin.CheckIn(FakeReader())
        chat.skip()
        chat.reply("12")  # read by code
        self.assertEqual((chat.field, chat.asked_again, chat.record["pain"]), ("pain", ["pain"], None))

    def test_no_pain_in_other_words_is_zero(self):
        text = "Nothing hurts at all."
        for value, quote, want in [(0, text, 0), (None, text, None), (5, text, None), (0, "no pain", None)]:
            chat = checkin.CheckIn(FakeReader(answer(value, [quote], status="none")))
            chat.skip()
            chat.reply(text)
            self.assertEqual((chat.record["pain"], chat.field), (want, "pain" if want is None else "sleep_hours"))

    def test_correction_then_confirm(self):
        change = {"field": "pain", "action": "set", "value": 5, "quotes": ["my pain is 5"]}
        chat = at_summary(answer(status="changed", changes=[change]))
        chat.reply("No, my pain is 5, not 3.")
        self.assertEqual((chat.stage, chat.record["pain"], chat.record["confirmed"]), ("summary", 5, None))
        chat.confirm()
        self.assertEqual((chat.stage, chat.record["confirmed"]), ("done", "Yes"))

    def test_bad_correction_changes_nothing(self):
        change = {"field": "pain", "action": "set", "value": 50, "quotes": ["50"]}
        chat = at_summary(answer(status="changed", changes=[change]))
        chat.reply("pain is 50")
        self.assertEqual((chat.stage, chat.record["pain"]), ("summary", None))

    def test_emergency_in_other_words_stops(self):
        chat = checkin.CheckIn(FakeReader(answer(4, ["good"], emergency=True)))
        chat.reply("good but my chest feels tight")
        self.assertEqual((chat.stage, chat.record["mood"]), ("emergency", None))
        chat = at_summary(answer(status="unclear", changes=[], emergency=True))
        chat.reply("my chest feels tight")
        self.assertEqual(chat.stage, "emergency")

    def test_medical_question_gets_fixed_reply(self):
        chat = checkin.CheckIn(FakeReader(answer(status="unclear", advice=True)))
        chat.reply("Should I take more pills?")
        self.assertIn(checkin.CARE_TEAM, [m["text"] for m in chat.messages])

    def test_ai_failure_saves_nothing_and_can_retry(self):
        chat = checkin.CheckIn(FakeReader(AIUnavailable("busy"), answer(4, ["Fairly good"])))
        chat.reply("Fairly good")
        self.assertEqual((chat.field, chat.record["mood"]), ("mood", None))
        chat.try_again()
        self.assertEqual((chat.field, chat.record["mood"]), ("pain", 4))


class Quick(unittest.TestCase):
    def test_clear_answers_are_read_by_code(self):
        cases = {
            "pain": {"3": 3, "Maybe a 3.": 3, "Maybe a three.": 3, "Okay, 9.": 9, "A 7.": 7, "Zero.": 0, "10 out of 10": 10,
                     "No pain": 0},
            "sleep_hours": {"7": 7, "7.5 hours": 7.5, "About seven hours.": 7, "Five and a half hours.": 5.5,
                            "7 and a half.": 7.5, "I slept 6 hours": 6},
            "mood": {"Low.": 2, "Good": 4, "VERY good!": 5, "okay": 3},
        }
        for field, replies in cases.items():
            for reply, value in replies.items():
                result = quick_answer(field, reply)
                self.assertEqual(check_value(field, result["value"], result["quotes"], reply), (True, value), reply)
        for reply in ["No.", "none", "No symptoms"]:
            self.assertEqual(quick_answer("symptoms", reply)["status"], "none")
        self.assertEqual(quick_answer("symptoms", "Yes")["status"], "unclear")
        self.assertEqual(quick_answer("pain", "Skip it please.")["status"], "skipped")
        self.assertEqual([quick_summary_answer(t) for t in ["Yes, that’s right.", "No.", "No, my pain is 5"]],
                         ["yes", "no", None])

    def test_anything_else_goes_to_ai(self):
        for field, replies in {
            "pain": ["It’s a 4. No wait, more like a 6.", "3 or 4", "3?", "3, but my chest feels tight", "no", "bad", "-3", "−3", "3-4",
                     "Same as yesterday.", "Like I said, 5.", "a 3 yesterday", "1,5"],
            "sleep_hours": ["Hardly any. 2 hours.", "From 11 to 6:30.", "On and off.", "6 to 7", "30 minutes", "7:30", "no",
                            "I slept 7 hours but I passed out"],
            "mood": ["Good, thanks.", "Not good", "4", "Pretty good", "good but my chest feels tight"],
            "symptoms": ["Nothing new.", "No fever, just a cough", "No, my chest feels tight", "No?", "not sure"],
        }.items():
            for reply in replies:
                self.assertIsNone(quick_answer(field, reply), (field, reply))

    def test_off_scale_numbers_still_ask_again(self):
        for field, skips, reply in [("pain", 1, "12."), ("sleep_hours", 2, "30 hours")]:
            chat = checkin.CheckIn(FakeReader())
            for _ in range(skips):
                chat.skip()
            chat.reply(reply)
            self.assertEqual((chat.field, chat.asked_again, chat.reader.calls), (field, [field], 0))


class Requests(unittest.TestCase):
    """Which models gemini_reader asks, and how often. No real requests are sent."""
    def ask(self, *results):
        sent, results = [], list(results)

        def fake_request(model, *_):
            sent.append(model)
            result = results.pop(0)
            if isinstance(result, Exception):
                raise result
            return result

        settings = {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "main", "GEMINI_BACKUP_MODEL": "backup"}
        with mock.patch.object(gemini_reader, "_request", fake_request), mock.patch.dict("os.environ", settings):
            try:
                return gemini_reader._ask("", {}, {}), sent
            except AIUnavailable:
                return "unavailable", sent

    def test_first_replies_at_the_same_moment_share_one_connection(self):
        def slow_client(**_):
            time.sleep(0.05)
            client = mock.Mock()
            client.interactions.create.return_value.output_text = "{}"
            return client

        gemini_reader._client.cache_clear()
        self.addCleanup(gemini_reader._client.cache_clear)
        with mock.patch.dict("os.environ", GEMINI_API_KEY="made-up"), \
                mock.patch.object(gemini_reader.genai, "Client", side_effect=slow_client) as made, \
                ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda _: gemini_reader._request("model", "", "", {"required": []}), range(8)))
        self.assertEqual(made.call_count, 1)

    def test_one_request_unless_it_fails(self):
        down = RuntimeError("503")
        self.assertEqual(self.ask("A"), ("A", ["main"]))
        self.assertEqual(self.ask(down, "B"), ("B", ["main", "backup"]))
        self.assertEqual(self.ask(down, down), ("unavailable", ["main", "backup"]))


class Voice(unittest.TestCase):
    def test_emergency_words_stop_before_any_other_ai_call(self):
        for text in ["I had some Chest Pain", "I can’t breathe", "I fainted", "No chest pain today"]:
            chat = checkin.CheckIn(FakeReader(text))
            chat.hear(recording())
            self.assertEqual((chat.stage, chat.reader.calls, chat.heard), ("emergency", 1, None))
            self.assertEqual(chat.aloud(), EMERGENCY_ALOUD)

    def test_words_wait_for_send(self):
        chat = checkin.CheckIn(FakeReader("Pretty good", answer(4, ["Pretty good"])))
        chat.hear(recording())
        self.assertEqual((chat.heard, chat.record["mood"], chat.reader.calls), ("Pretty good", None, 1))
        chat.send_heard()
        self.assertEqual((chat.heard, chat.record["mood"], chat.reader.calls), (None, 4, 2))

    def test_record_again_drops_the_words(self):
        chat = checkin.CheckIn(FakeReader("Pretty wood"))
        chat.hear(recording())
        chat.record_again()
        chat.send_heard()
        self.assertEqual((chat.heard, chat.field, chat.reader.calls), (None, "mood", 1))

    def test_bad_recordings_never_reach_the_ai(self):
        for audio, problem in [(recording(0), "quiet"), (recording(seconds=61), "long"), (b"junk", "unreadable")]:
            chat = checkin.CheckIn(FakeReader())
            chat.hear(audio)
            self.assertEqual((chat.reader.calls, chat.field), (0, "mood"))
            self.assertEqual(chat.messages[-1]["text"], checkin.RECORDING_PROBLEMS[problem])

    def test_ai_trouble_or_no_words(self):
        for result, problem in [(AIUnavailable("busy"), "trouble"), ("", "quiet")]:
            chat = checkin.CheckIn(FakeReader(result))
            chat.hear(recording())
            self.assertEqual((chat.heard, chat.messages[-1]["text"]), (None, checkin.RECORDING_PROBLEMS[problem]))

    def test_only_fixed_text_is_read_aloud(self):
        chat = checkin.CheckIn(FakeReader("ZEBRA sore", "ZEBRA sore", answer(quotes=["ZEBRA sore"])))
        for _ in range(3):
            chat.skip()
        spoken = [chat.aloud()]
        chat.hear(recording())
        spoken.append(chat.aloud())
        chat.record_again()
        chat.hear(recording())
        chat.send_heard()
        self.assertEqual(chat.record["symptoms"], "ZEBRA sore")
        spoken.append(chat.aloud())
        chat.confirm()
        spoken.append(chat.aloud())
        self.assertNotIn("ZEBRA", " ".join(spoken))
        self.assertEqual(spoken[2], checkin.SUMMARY_QUESTION)


if __name__ == "__main__":
    unittest.main()
