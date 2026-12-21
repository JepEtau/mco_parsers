from dataclasses import dataclass
from pathlib import Path
from typing import Optional, overload

from .chapter import Chapter

from denc import (
    VideoStream,
)


@dataclass
class InterlacedInput:
    filepath: Path = Path()



@dataclass
class ProgressiveInput:
    filepath: Path = Path()
    cache: str = ""
    enable: bool = ""
    start: int = ""
    count: int = ""
    info: VideoStream = None



class Inputs:
    _interlaced: InterlacedInput
    progressives: dict[Chapter | str, ProgressiveInput]

    def __init__(self, interlaced: InterlacedInput, progressive: ProgressiveInput):
        self._interlaced = interlaced
        self.progressives = {'default': progressive}

    @property
    def interlaced(self) -> InterlacedInput:
        return self._interlaced

    @interlaced.setter
    def interlaced(self, interlaced: InterlacedInput) -> None:
        self._interlaced = interlaced


    def progressive(self, k_ch: Chapter | None = None) -> ProgressiveInput:
        if k_ch is None:
            return self.progressives['default']
        return self.progressives[k_ch]

    @overload
    def set_progressive(self, progressive: ProgressiveInput) -> None: ...
    @overload
    def set_progressive(self, k_ch: Chapter, progressive: ProgressiveInput) -> None: ...
    def set_progressive(self,
        k_ch: Optional[Chapter] = None,
        progressive: Optional[ProgressiveInput] = None
    ):
        if k_ch is None:
            self.progressives['default'] = progressive
        else:
            self.progressives[k_ch] = progressive

    def __str__(self) -> str:
        return str(self.progressives)


