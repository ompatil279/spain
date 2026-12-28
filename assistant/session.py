"""Single-operator local scenario journal. No live feeds or UE control sockets."""
from datetime import date, datetime, time
import json
import re
import secrets
import sqlite3

from assistant import evidence as refs
from assistant.commands import Intent, parse
from simulation.frame import madrid_utc
from traffic.experiment import LANE


def prepare(cmd, street, lane, day):
    key, arg = cmd.intent, cmd.value
    if key == Intent.SIGNALS:
        return refs.signals(), [refs.SIGNALS], None
    if key == Intent.QUEUE:
        return refs.queues(), [refs.PLAN], None
    if key == Intent.FORECAST:
        return refs.forecast(), [refs.FORECAST], None
    if key == Intent.FOLLOW:
        refs.read(refs.GUIDE)
        return ("Barceloneta is outside this Eixample pilot. Only a candidate café and plaza walk "
                "is available. No tourist tracking is connected.", [refs.GUIDE], None)
    if key == Intent.RAIN:
        refs.read(refs.SKY)
        utc = madrid_utc(datetime.combine(day, time.fromisoformat(arg)))
        return (f"Set heavy rain (18 mm/h) on {day} at {arg} Madrid time "
                f"({utc:%H:%M} UTC). Weather preset only, no live rendering.",
                [refs.SKY], dict(preset=4, utc=utc.isoformat()))
    if key == Intent.TOUR:
        guide = refs.read(refs.GUIDE)
        refs.read(refs.SKY)
        return (f"Create a {guide['distance_m']:.1f} m optional sunset walk with "
                f"{len(guide['instructions'])} markers using the June 21 dusk preset at 21:15 Madrid. "
                "You control movement.", [refs.GUIDE, refs.SKY],
                dict(utc="2026-06-21T19:15:00+00:00", markers=[r[1:3] for r in guide["instructions"]]))
    if key == Intent.PEDESTRIAN:
        name = refs.road(street if arg == "this street" else arg)
        return (f"Mark {name} as a pedestrian proposal. Visual only. Routing stays unchanged.",
                [refs.STREETS], dict(street=name, visual_only=True))
    base = refs.read(refs.PLAN)["scenarios"][0]
    if key == Intent.CLOSE:
        chosen = lane if arg == "this lane" else arg[5:]
        if not chosen:
            raise ValueError("Which lane? Select Aragó lane 0 first.")
        if chosen != LANE:
            raise ValueError("Unknown or unsupported lane ID.")
        return ("Restrict Aragó lane 0 for the first two simulation hours. "
                "Export only. The one-minute departure sample cannot measure two hours of demand.",
                [refs.PLAN], dict(lane=LANE, duration_s=7200, network=base["key"]))
    if key == Intent.DEMAND:
        total = base["arms"][0]["requested"]
        added = (total*int(arg)+50)//100
        return (f"Increase baseline demand by {arg}% from {total} to {total+added} trips "
                "in the one-minute synthetic departure sample. Export only.",
                [refs.PLAN], dict(percent=int(arg), added=added, network=base["key"]))
    raise ValueError("Unsupported action")


class Session:
    def __init__(self, path, day=date(2026, 6, 21), translate=None):
        self.day, self.translate = day, translate
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS journal(
            seq INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP,
            id TEXT UNIQUE, request TEXT, response TEXT, stack TEXT, pending TEXT)""")

    def current(self):
        row = self.db.execute("SELECT stack,pending FROM journal ORDER BY seq DESC LIMIT 1").fetchone()
        return tuple(map(json.loads, row)) if row else ([], None)

    def history(self):
        return [dict(time=t, id=i, status=json.loads(r)["status"]) for t, i, r in
                self.db.execute("SELECT stamp,id,response FROM journal ORDER BY seq DESC LIMIT 20")]

    def request(self, rid, text="", street="", lane="", action="ask", token=""):
        if (not all(type(x) is str and len(x) <= 300 for x in (rid, text, street, lane, action, token))
                or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", rid)):
            raise ValueError("Invalid request fields")
        raw = json.dumps([text, street, lane, action, token])
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            existing = self.db.execute("SELECT request,response FROM journal WHERE id=?", (rid,)).fetchone()
            if existing:
                if existing[0] != raw:
                    raise ValueError("Request ID already used for a different message")
                return json.loads(existing[1])
            stack, pending = self.current()
            state = stack[-1] if stack else {}
            status, sources = "answer", []
            try:
                if action == "ask":
                    pending = None
                    cmd = parse(text, self.translate)
                    message, sources, change = prepare(cmd, street, lane, self.day)
                    if change:
                        if state.get(cmd.intent.value) == change:
                            status, message = "unchanged", "Already applied. No additional change."
                        else:
                            status = "preview"
                            pending = dict(token=secrets.token_hex(16), key=cmd.intent.value,
                                           change=change, sources=sources)
                elif action == "apply":
                    if not pending or not secrets.compare_digest(token.encode(), pending["token"].encode()):
                        raise ValueError("Preview missing or stale. Request it again.")
                    sources = pending["sources"]
                    for source in sources:
                        refs.read(source)
                    state = {**state, pending["key"]: pending["change"]}
                    stack.append(state)
                    status, message, pending = "applied", "Applied to the local scenario.", None
                elif action == "undo":
                    pending = None
                    if not stack:
                        raise ValueError("Already at baseline.")
                    stack.pop()
                    state = stack[-1] if stack else {}
                    status, message = "undone", "Previous scenario restored."
                else:
                    raise ValueError("Unsupported operation")
            except (ValueError, OSError) as error:
                status, message, pending = "rejected", str(error), None
            result = dict(status=status, message=message, sources=sources, state=state,
                          token=pending["token"] if pending else None)
            self.db.execute("INSERT INTO journal(id,request,response,stack,pending) VALUES(?,?,?,?,?)",
                            (rid, raw, json.dumps(result), json.dumps(stack), json.dumps(pending)))
            return result
