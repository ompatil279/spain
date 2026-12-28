"""Seeded policy comparison. Torch, Gymnasium and SB3 are optional dependencies."""
import argparse
import json
from pathlib import Path

import gymnasium as gym
import numpy as np
import stable_baselines3 as sb
import torch

from traffic.signal_lab import Trial, baseline, demand, run
from traffic.signal_site import verify

LOADS = {"light": (.12, .04, .08), "commute": (.33, .09, .21),
         "crossing": (.22, .11, .36)}
SEEDS = (2511, 2512, 2513, 2514, 2515)


def encode(obs):
    return np.minimum(1, np.array(obs, dtype=np.float32) /
                      np.array([7, 25, 30, 15, 30], dtype=np.float32))


class QueueEnv(gym.Env):
    observation_space = gym.spaces.Box(0, 1, (5,), np.float32)
    action_space = gym.spaces.Discrete(2)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        rates = ((.16, .06, .12), (.27, .08, .25))[self.np_random.integers(2)]
        self.trial = Trial(demand(int(self.np_random.integers(100000, 999999)), rates, 300))
        return encode(self.trial.observe()), {}

    def step(self, action):
        reward = self.trial.step(int(action))
        return encode(self.trial.observe()), reward, False, self.trial.t == 300, {}


def train():
    torch.set_num_threads(1)
    model = sb.PPO("MlpPolicy", QueueEnv(), seed=25, device="cpu", n_steps=512,
                   batch_size=64, n_epochs=4, policy_kwargs={"net_arch": [32, 32]})
    model.learn(8192)
    return model


def compare(site, out):
    out.mkdir(exist_ok=False)
    model = train()
    model.save(out/"policy")
    frozen = sb.PPO.load(out/"policy.zip", device="cpu")

    def learned(obs):
        return int(frozen.predict(encode(obs), deterministic=True)[0].item())

    policies = {"fixed": lambda o: baseline("fixed", o),
                "responsive": lambda o: baseline("responsive", o), "ppo": learned}
    rows = []
    with (out/"events.jsonl").open("w") as log:
        for load, rates in LOADS.items():
            for seed in SEEDS:
                arrivals = demand(seed, rates, 600)
                for outage in (False, True):
                    for name, policy in policies.items():
                        trial = run(arrivals, policy, outage)
                        result = trial.result()
                        key = dict(load=load, seed=seed, outage=outage, policy=name)
                        if any(a != b+c for a, b, c in zip(map(sum, zip(*arrivals)),
                                                           result["completed"], result["unfinished"])):
                            raise RuntimeError("lost requests")
                        rows.append(dict(**key, **result))
                        print(json.dumps(dict(**key, phases=trial.trace, overrides=trial.log)), file=log)
    verdict = {p: "reject" if any(r["violations"] for r in rows if r["policy"] == p)
               else "passed fixture" for p in policies}
    data = dict(site=site, rates=LOADS, torch=torch.__version__, sb3=sb.__version__,
                verdict=verdict, rows=rows)
    (out/"results.json").write_text(json.dumps(data, allow_nan=False)+"\n")
    print(verdict)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    for arg in ("osm", "network", "out"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    compare(verify(args.osm, args.network), args.out)
