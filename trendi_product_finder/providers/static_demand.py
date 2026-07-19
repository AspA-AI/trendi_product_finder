from __future__ import annotations


class StaticDemandProvider:
    def __init__(self, score: float = 50.0, note: str = "google trends disabled for now") -> None:
        self.score = float(score)
        self.note = note

    def demand_score(self, keyword: str) -> tuple[float, list[str]]:
        return self.score, [self.note]

