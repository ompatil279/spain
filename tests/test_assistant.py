import unittest

from assistant.commands import Intent, parse
from assistant import evidence as refs


class Commands(unittest.TestCase):
    def test_examples(self):
        for text, intent in [
            ("Show heavy rain at 18:30", Intent.RAIN),
            ("Increase demand by 40%", Intent.DEMAND),
            ("Close this lane for two hours", Intent.CLOSE),
            ("Show the five most congested intersections", Intent.QUEUE),
            ("Pedestrianize this street", Intent.PEDESTRIAN),
            ("Compare fixed and AI signals", Intent.SIGNALS),
            ("Create a sunset tour", Intent.TOUR),
            ("Follow a tourist to Barceloneta", Intent.FOLLOW),
        ]:
            self.assertEqual(parse(text).intent, intent)

    def test_adapter(self):
        def offline(*_):
            raise ConnectionError()
        self.assertEqual(parse("Compare fixed and AI signals", offline).intent, Intent.SIGNALS)
        self.assertRaisesRegex(ValueError, "offline", parse, "hello", offline)
        self.assertEqual(parse("bump traffic", lambda *_: dict(intent="demand", value="40")),
                         parse("Increase demand by 40%"))
        for bad in [dict(intent="confirm", value=""), dict(intent="tour", value="", shell="pwd"),
                    dict(intent="demand", value=99), dict(intent="rain", value="25:10")]:
            self.assertRaises(ValueError, parse, "try it", lambda *_: bad)

    def test_sources(self):
        self.assertIn("1 of 5", refs.queues())
        self.assertIn("9 of 30", refs.signals())
        self.assertIn("0.5781", refs.forecast())
        self.assertEqual(refs.road("arago"), "Carrer d'Aragó")
        self.assertRaisesRegex(ValueError, "Which", refs.road, "Diagonal")
        self.assertRaisesRegex(ValueError, "No such", refs.road, "fictional")
        self.assertRaises(ValueError, refs.read, "README.md")
