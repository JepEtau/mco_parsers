
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Filter:
    sequence: str | list[str] = ''
    hash: str = ''
    # TODO remove
    # id: str | None = None
    task_name: str = ''
    size: tuple[int, int] = ()
    steps: list[Any] = field(default_factory=list)


