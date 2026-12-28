"""Closed command vocabulary. Model adapters receive user text and schema only."""
from dataclasses import dataclass
from datetime import time
from enum import Enum
import re
import unicodedata


class Intent(str, Enum):
    RAIN = "rain"
    DEMAND = "demand"
    CLOSE = "close"
    PEDESTRIAN = "pedestrian"
    TOUR = "tour"
    QUEUE = "queue"
    SIGNALS = "signals"
    FOLLOW = "follow"
    FORECAST = "forecast"


@dataclass(frozen=True)
class Command:
    intent: Intent
    value: str = ""


# The same patterns validate deterministic captures and translated values.
REGISTRY = {
    Intent.RAIN: (r"(?:show|set) heavy rain at {}", r"[0-9]{1,2}:[0-9]{2}"),
    Intent.DEMAND: (r"(?:increase|raise) demand by {}%", r"[1-9][0-9]?|100"),
    Intent.CLOSE: (r"close {} for (?:two|2) hours", r"this lane|lane [a-z0-9_#.-]{1,60}"),
    Intent.PEDESTRIAN: (r"pedestriani[zs]e {}", r"[\w '().-]{1,90}"),
    Intent.TOUR: (r"(?:create|plan) a sunset tour", ""),
    Intent.QUEUE: (r"(?:show|list) (?:the )?(?:five|5) most congested intersections", ""),
    Intent.SIGNALS: (r"compare fixed and (?:ai|ppo) signals", ""),
    Intent.FOLLOW: (r"follow a tourist to barceloneta", ""),
    Intent.FORECAST: (r"(?:show|explain) (?:the )?forecast model", ""),
}


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold().replace("’", "'"))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


def validate(obj):
    if type(obj) is not dict or set(obj) != {"intent", "value"}:
        raise ValueError("Expected only intent and value")
    if any(type(v) is not str or len(v) > 100 for v in obj.values()):
        raise ValueError("Invalid command fields")
    if obj["intent"] not in {key.value for key in REGISTRY}:
        raise ValueError("Unsupported action")
    intent = Intent(obj["intent"])
    value = normalize(obj["value"])
    if not re.fullmatch(REGISTRY[intent][1], value):
        raise ValueError("Invalid command parameter")
    if intent == Intent.RAIN:
        try:
            value = time(*map(int, value.split(":"))).strftime("%H:%M")
        except ValueError:
            raise ValueError("Invalid Madrid clock time") from None
    return Command(intent, value)


def parse(text, translate=None):
    if type(text) is not str or not text.strip() or len(text) > 300:
        raise ValueError("Enter a short city command")
    normalized = normalize(text).rstrip("?.!")
    for intent, (expression, pattern) in REGISTRY.items():
        match = re.fullmatch(expression.replace("{}", "("+pattern+")"), normalized)
        if match:
            return validate(dict(intent=intent.value, value=match[1] if pattern else ""))
    if translate:
        schema = {k.value: dict(example_pattern=fmt, value_pattern=pat)
                  for k, (fmt, pat) in REGISTRY.items()}
        try:
            proposal = translate(text, schema)
        except (OSError, TimeoutError, RuntimeError):
            raise ValueError("Inference offline. Use a listed command.") from None
        return validate(proposal)
    raise ValueError("Unsupported request. Choose a listed command.")
