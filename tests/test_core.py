import unittest
from minutes import core


class Consent(unittest.TestCase):
    def test_announced_and_agreed(self):
        t = "Good evening. This meeting is being recorded to prepare the minutes. Is everyone okay? Yes. Yes, that's fine."
        self.assertEqual(core.consent_check(t)[0], "confirmed")

    def test_no_announcement(self):
        self.assertEqual(core.consent_check("Okay, first item, the budget. We have four thousand dollars.")[0], "not confirmed")

    def test_announced_but_nobody_agrees(self):
        t = "This meeting is being recorded. First item, the budget for the spring."
        self.assertEqual(core.consent_check(t)[0], "not confirmed")

    def test_objection_wins(self):
        t = "This meeting is being recorded. Yes. Please don't record this part, I object."
        self.assertEqual(core.consent_check(t)[0], "objection")

    def test_only_the_start_counts(self):
        late = " ".join(["filler"] * 500) + " this meeting is being recorded yes"
        self.assertEqual(core.consent_check(late)[0], "not confirmed")


class Chunking(unittest.TestCase):
    def test_short_is_one_piece(self):
        self.assertEqual(core.chunk("a b c", 10), ["a b c"])

    def test_long_overlaps_and_covers_everything(self):
        words = [f"w{i}" for i in range(1000)]
        parts = core.chunk(" ".join(words), 300, 50)
        self.assertGreater(len(parts), 3)
        self.assertEqual(parts[0].split()[-50:], parts[1].split()[:50])
        self.assertEqual(parts[-1].split()[-1], "w999")


class Output(unittest.TestCase):
    def test_thinking_removed(self):
        self.assertEqual(core.strip_thinking("<think>hmm</think>\n# Minutes"), "# Minutes")

    def test_header_flags_missing_consent(self):
        self.assertIn("CONSENT NOT CONFIRMED", core.header("not confirmed", "x", "a.m4a", 60))
        self.assertIn("Nothing was sent online", core.header("confirmed", "x", "a.m4a", 60))


if __name__ == "__main__":
    unittest.main()
