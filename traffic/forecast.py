"""Forecast the category of a completed five-minute bin, separately per section."""
from collections import Counter
from datetime import timedelta
from time import perf_counter_ns

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, IsolationForest
from sklearn.metrics import f1_score

from simulation.frame import MADRID
from traffic.calibration import CLASSES, STEP

HORIZONS = (15, 30, 60)
LAGS = (0, 5, 15, 30, 60)
DAY = timedelta(days=1)


def features(series, origin, minutes):
    """Origin is the start of the latest completed bin. Never interpolate gaps."""
    if minutes not in HORIZONS or origin.tzinfo is None:
        raise ValueError("invalid horizon or timestamp")
    values = [series.get(origin - timedelta(minutes=i)) for i in LAGS]
    if any(v not in CLASSES for v in values):
        return None
    target = (origin + timedelta(minutes=minutes)).astimezone(MADRID)
    return values + [target.weekday(), target.hour * 60 + target.minute]


def season(series, origin, minutes):
    # Same Madrid wall clock one week before the target. Missing history
    # falls back to the latest known valid category at this origin.
    local = (origin + timedelta(minutes=minutes)).astimezone(MADRID)
    previous = (local - 7 * DAY).astimezone(origin.tzinfo)
    value = series.get(previous) if previous.astimezone(MADRID) == local - 7 * DAY else None
    return value if value in CLASSES else series.get(origin)


def predict(model, series, origin, minutes):
    current = series.get(origin)
    if current not in CLASSES:
        return None, "unavailable", None
    row = features(series, origin, minutes)
    if model is None or row is None:
        return current, "persistence", None
    probabilities = model.predict_proba([row])[0]
    return int(model.classes_[np.argmax(probabilities)]), "experimental", float(max(probabilities))


def windows(lock):
    if lock.tzinfo is None or lock.minute % 5 or lock.second or lock.microsecond:
        raise ValueError("require an offset-aware five-minute boundary")
    for index, label in enumerate(("rolling1", "rolling2", "locked")):
        start = lock + (index - 2) * DAY
        yield label, start, start + DAY


def split(series, start, end, minutes):
    delta = timedelta(minutes=minutes)
    train, test = [], []
    for t, value in sorted(series.items()):
        target = t + delta
        if value not in CLASSES or series.get(target) not in CLASSES:
            continue
        if target < start:
            row = features(series, t, minutes)
            if row is not None:
                train.append((row, series[target]))
        elif start <= t and target < end:
            test.append(t)
    return train, test


def scores(records):
    if not records:
        return {"n": 0}
    return dict(n=len(records), **{
        key: round(float(f1_score([r["actual"] for r in records], [r[key] for r in records],
                                  labels=CLASSES, average="macro", zero_division=0)), 4)
        for key in ("persistence", "seasonal", "candidate")})


def evaluate(series, lock, rain=None, reviews=None):
    rain, reviews = rain or {}, reviews or {}
    results, predictions, alerts = [], [], []
    for label, start, end in windows(lock):
        history = [features(series, t, 15)[:5] for t in sorted(series)
                   if t < start and features(series, t, 15) is not None]
        times = [t for t in sorted(series) if start <= t < end and features(series, t, 15)]
        if len(history) >= 100 and times:
            detector = IsolationForest(random_state=24, n_estimators=64).fit(history)
            decisions = detector.decision_function([features(series, t, 15)[:5] for t in times])
            alerts.extend(dict(period=label, slot=t.isoformat(), score=float(d),
                               alert=bool(d < 0), reviewed=reviews.get(t))
                          for t, d in zip(times, decisions))
        for h in HORIZONS:
            train, test = split(series, start, end, h)
            summary = dict(period=label, start=start.isoformat(), end=end.isoformat(),
                           minutes=h, train=len(train), eligible=len(test))
            results.append(summary)
            if len(train) < 100 or len(set(y for _, y in train)) < 2 or not test:
                summary["status"] = "insufficient data"
                continue
            x, y = zip(*train)
            model = GradientBoostingClassifier(n_estimators=24, max_depth=2, random_state=24)
            model.fit(x, y)
            rows, costs = [], []
            for t in test:
                target = t + timedelta(minutes=h)
                local = target.astimezone(MADRID)
                before = perf_counter_ns()
                value, mode, confidence = predict(model, series, t, h)
                costs.append((perf_counter_ns() - before) / 1e6)
                peak = local.weekday() < 5 and local.hour in (7, 8, 9, 17, 18, 19)
                rows.append(dict(period=label, origin=t.isoformat(), minutes=h,
                                 target=target.isoformat(), actual=series[target],
                                 persistence=series[t], seasonal=season(series, t, h),
                                 candidate=value, mode=mode, max_probability=confidence,
                                 peak=peak, rain=rain.get(target)))
            predictions.extend(rows)
            summary.update(status="experimental", overall=scores(rows),
                           fallback=sum(r["mode"] == "persistence" for r in rows),
                           latency_ms_p50_p95=np.percentile(costs, [50, 95]).tolist(),
                           slices={name: scores([r for r in rows if r[field] is value])
                                   for name, field, value in (
                                       ("peak", "peak", True), ("other", "peak", False),
                                       ("wet", "rain", True), ("dry", "rain", False),
                                       ("unknown", "rain", None))})
    reviewed = [a for a in alerts if a["reviewed"] is not None]
    counts = Counter((a["alert"], a["reviewed"]) for a in reviewed)
    return dict(results=results, predictions=predictions, alerts=alerts,
                review=dict(n=len(reviewed), tp=counts[True, True], fp=counts[True, False],
                            fn=counts[False, True], tn=counts[False, False]) if reviewed else None)
