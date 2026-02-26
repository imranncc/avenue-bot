"""Offline gradebook simulation. All records belong to the demo."""
from dataclasses import dataclass, replace
from decimal import Decimal
from preview import slot, score, Review, allowed


@dataclass(frozen=True)
class Cell:
    key: str
    mark: Decimal | None = None
    locked: bool = False

    def __post_init__(self):
        object.__setattr__(self, "key", slot(self.key))
        if self.mark is not None:
            object.__setattr__(self, "mark", score(str(self.mark)))
        if type(self.locked) is not bool:
            raise ValueError("permission")
