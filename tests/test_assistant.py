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


class Journal(unittest.TestCase):
    def setUp(self):
        from assistant.session import Session
        self.session = Session(":memory:")
        self.ask = self.session.request
        self.addCleanup(self.session.db.close)

    def test_repeat_and_undo(self):
        first = self.ask("one", "increase demand by 40%")
        self.assertEqual(first["state"], {})
        self.assertEqual(first, self.ask("one", "increase demand by 40%"))
        self.assertRaises(ValueError, self.ask, "one", "something else")
        change = self.ask("two", action="apply", token=first["token"])
        self.assertEqual(change["state"]["demand"]["added"], 10)
        self.assertEqual(change, self.ask("two", action="apply", token=first["token"]))
        self.assertEqual(self.ask("three", "increase demand by 40%")["status"], "unchanged")
        self.assertEqual(self.ask("four", action="undo")["state"], {})
        self.assertEqual(len(self.session.history()), 4)

    def test_context(self):
        from traffic.experiment import LANE
        close = "Close this lane for two hours"
        self.assertIn("Which lane", self.ask("a", close)["message"])
        self.assertEqual(self.ask("b", close, lane="99")["status"], "rejected")
        pending = self.ask("c", close, lane=LANE)
        self.assertEqual(pending["status"], "preview")
        self.assertIn("Which street", self.ask("d", "Pedestrianize this street")["message"])
        self.assertEqual(self.ask("e", action="apply", token=pending["token"])["status"], "rejected")
        self.assertIn("Girona", self.ask("f", "Pedestrianize this street", street="Girona")["message"])
        self.assertIn("outside", self.ask("g", "Follow a tourist to Barceloneta")["message"])

    def test_timezone_and_tour(self):
        from datetime import date
        self.assertIn("16:30 UTC", self.ask("a", "Show heavy rain at 18:30")["message"])
        for i, d in enumerate((date(2026, 3, 29), date(2026, 10, 25))):
            self.session.day = d
            self.assertEqual(self.ask(str(i), "Show heavy rain at 02:30")["status"], "rejected")
        preview = self.ask("b", "Create a sunset tour")
        state = self.ask("c", action="apply", token=preview["token"])["state"]
        self.assertEqual(len(state["tour"]["markers"]), 10)


class Adapter(unittest.TestCase):
    def test_wire_format_and_isolation(self):
        from assistant.server import local_translation
        from unittest.mock import patch
        import json
        with patch("assistant.server.HTTPConnection") as http:
            conn = http.return_value
            response = conn.getresponse.return_value
            response.status = 200
            def reply(payload):
                response.read.return_value = json.dumps(dict(choices=[
                    dict(message=dict(content=json.dumps(payload)))])).encode()
            reply(dict(intent="demand", value="40"))
            translate = local_translation(8080)
            self.assertEqual(parse("more cars please", translate), parse("Increase demand by 40%"))
            http.assert_called_once_with("127.0.0.1", 8080, timeout=5)
            body = json.loads(conn.request.call_args.args[2])
            self.assertEqual(body["messages"][1], dict(role="user", content="more cars please"))
            self.assertNotIn("26-planning.json", str(body))
            reply(dict(intent="apply", value=""))
            self.assertRaises(ValueError, parse, "execute", translate)
            response.status = 503
            self.assertRaisesRegex(ValueError, "offline", parse, "execute", translate)


class NetworkRevision(unittest.TestCase):
    def test_only_comments_can_change(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from hashlib import sha256
        from assistant.export import revision
        with TemporaryDirectory() as folder:
            path = Path(folder)/"net.xml"
            original = b'<net><lane speed="5"></lane></net>'
            with patch("assistant.export.CANONICAL", sha256(original).hexdigest()):
                path.write_bytes(b"<!--new date-->" + original)
                self.assertEqual(revision(path, "old"), sha256(path.read_bytes()).hexdigest())
                path.write_bytes(original.replace(b"5", b"9"))
                self.assertRaises(ValueError, revision, path, "old")
