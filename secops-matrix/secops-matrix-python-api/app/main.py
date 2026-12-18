"""Risk engine: deterministic scoring so results are auditable and unit-testable."""
from enum import IntEnum
from fastapi import FastAPI
from pydantic import BaseModel


class Level(IntEnum):
    low = 1
    medium = 2
    high = 3
    critical = 4


class ScoreIn(BaseModel):
    likelihood: str
    impact: str


app = FastAPI(title="secops-matrix risk engine")


def score(likelihood: str, impact: str) -> int:
    """Risk = likelihood x impact on a 1..16 scale."""
    return Level[likelihood].value * Level[impact].value


@app.get("/healthz")
def healthz() -> str:
    return "ok"


@app.post("/score")
def score_endpoint(body: ScoreIn) -> dict:
    return {"score": score(body.likelihood, body.impact)}
