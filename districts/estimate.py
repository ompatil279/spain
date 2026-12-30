"""Forecast comparable cells using complete, accepted production logs only."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path

TASKS = {"survey", "art", "integration", "qa"}


def estimate(rows, count):
    if type(count) is not int or count <= 0:
        raise ValueError("positive cell count required")
    hours = cost = Decimal(0)
    work = {}
    for row in rows:
        cell, task = row["cell"].strip(), row["task"]
        done = work.setdefault(cell,set())
        if not cell or task in done or task not in TASKS or row["accepted"] != "yes":
            raise ValueError("expected one accepted total per cell and task")
        measured, rate = Decimal(row["hours"]), Decimal(row["eur_per_hour"])
        if any(not v.is_finite() or v <= 0 for v in (measured,rate)):
            raise ValueError("positive measured hours and hourly rate required")
        done.add(task)
        hours += measured
        cost += measured*rate
    if not work or any(tasks != TASKS for tasks in work.values()):
        raise ValueError("missing accepted production hours")
    return {"sample_cells":len(work), "target_cells":count,
            "hours":round(hours*count/len(work),2), "labour_eur":round(cost*count/len(work),2)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("log",type=Path)
    cli.add_argument("--cells",type=int,required=True)
    args = cli.parse_args()
    with args.log.open(encoding="utf-8-sig",newline="") as stream:
        print(estimate(csv.DictReader(stream),args.cells))
