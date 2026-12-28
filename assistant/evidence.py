"""Read pinned project evidence as data, never as executable commands."""
import json
from pathlib import Path
import re

from assistant.commands import normalize
from geospatial.integrity import digest
from traffic.signal_report import summary

ROOT = Path(__file__).resolve().parents[1]
FILES = json.loads(Path(__file__).with_name("sources.json").read_bytes())
STREETS = "geospatial/inputs/streets.json"
PLAN = "docs/evidence/26-planning.json"
SIGNALS = "docs/evidence/25-results.json"
FORECAST = "docs/decisions/024-forecast.md"
GUIDE = "docs/evidence/15-guide.json"
SKY = "docs/decisions/013-atmosphere.md"


def read(key):
    path = ROOT/key
    if key not in FILES or digest(path) != FILES[key]:
        raise ValueError("Evidence missing or changed. Review the source before use.")
    return json.loads(path.read_bytes()) if key.endswith(".json") else path.read_text(encoding="utf8")


def road(value):
    if not value or value == "this street":
        raise ValueError("Which street? Select a street or give its full name.")
    names = {v[0]["name"] for v in read(STREETS)["ways"].values()
             if "highway" in v[0] and "name" in v[0]}
    name = normalize(value)
    exact = [n for n in names if normalize(n) == name]
    matches = exact or sorted(n for n in names if re.search(r"\b"+re.escape(name)+r"\b", normalize(n)))
    if not matches:
        raise ValueError("No such road in the pilot street inventory.")
    if len(matches) > 1:
        raise ValueError("Which street? " + " / ".join(matches))
    return matches[0]


def signals():
    records = summary(read(SIGNALS))
    fixed, _, ppo = records[:3]
    failed = sum(r["failed"] for r in records if r["policy"] == "ppo")
    return (f"Aragó · Synthetic trials 2511–2515. With normal sensors, fixed timing served "
            f"{fixed['completed']:.1f} requests per run versus {ppo['completed']:.1f} for PPO. "
            f"Pedestrians waited {fixed['walk']:.2f} s versus {ppo['walk']:.2f} s. "
            f"PPO was rejected after {failed} of 30 runs breached the wait limit, including outages.")


def queues():
    base = read(PLAN)["scenarios"][0]
    if base["edits"] or any(r["missing_ids"] for r in base["arms"]):
        raise ValueError("Baseline incomplete")
    return (f"1 of 5 available · Aragó × Girona. The approach averaged "
            f"{base['averages']['queue_p95_m']:.2f} m for its 95th-percentile queue. "
            "Only this approach has comparable measurements. Synthetic SUMO baseline, seeds 279–283.")


def forecast():
    card = read(FORECAST)
    match = re.search(r"Final synthetic weekly F1 was ([\d., and]+?) in horizon order\. Boosting", card)
    if not match:
        raise ValueError("Model card format changed")
    return ("Trial 24 · Weekly baseline macro F1 at 15, 30 and 60 minutes was "
            + match[1] + ". Synthetic data only. No calibrated city forecast.")
