from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class Dataset(Model):
    name: Literal['eixample-16']
    network: str = Field(pattern=r'^[a-f0-9]{64}$')


class Scenario(Model):
    dataset: UUID
    seed: int = Field(strict=True, ge=279, le=283)
    closed: bool = Field(strict=True)
    weather: Literal['clear', 'wet'] = 'clear'


class View(Model):
    name: str = Field(min_length=1, max_length=60, pattern=r'^[\w .-]+$')
    east_m: float = Field(ge=-191, le=191)
    north_m: float = Field(ge=-191, le=191)
    up_m: float = Field(ge=-5, le=200)
    pitch: float = Field(ge=-90, le=90)
    yaw: float = Field(ge=-180, le=180)
    fov: float = Field(ge=35, le=110)


class Start(Model):
    scenario: UUID


class Run(Start):
    settings: Scenario
    network: str
    result: dict | None = None


class Record(Model):
    id: UUID
    revision: int
    kind: Literal['runs','datasets','scenarios','views']
    state: Literal['ready','queued','running','completed','failed','cancelled']
    body: Dataset | Scenario | Run | View


class Comparison(Model):
    completion: float
    median_time_s: float | None
    queue_p95_m: float
    mean_wait_s: float | None
    boundary_spill_samples: int
    survivor_bias: bool


class PairRequest(Model):
    dataset: UUID
    seed: int = Field(strict=True, ge=279, le=283)
    weather: Literal['clear', 'wet'] = 'clear'


class Pair(Model):
    id: UUID
    baseline: UUID
    closure: UUID
    settings: PairRequest
