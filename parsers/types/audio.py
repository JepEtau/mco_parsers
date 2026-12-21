from dataclasses import dataclass, field
from typing import Literal, TypedDict
from .chapter import Chapter

# unless specified, timestamps and duration are in ms


class AudioSrc(TypedDict):
    k_ed: str
    k_ep: str



class AudioSegment(TypedDict):
    start: int
    end: int
    duration: int

    avsync: int
    gain: int
    silence: int



class ChapterAudio(TypedDict):
    # unit: ms
    start: int
    end: int
    duration: int

    avsync: int
    silence: int

    fadein: int
    fadeout: int
    fade_alg: Literal['sin', 'cos']

    segments: list[AudioSegment]

    src: AudioSrc
    lang: Literal['fr', 'en']

    # nb of frames
    count: int



@dataclass
class AudioTrack:
    chapters: dict[Chapter, ChapterAudio] = field(default_factory=dict)
    lang: Literal['fr', 'en'] = 'en'
    src_ed: str | None = None
    src_ep: str | None = None

    def set_source(self, edition: str, episode: str | None) -> None:
        self.src_ed = edition
        self.src_ep = episode

    def edition(self) -> str | None:
        """Return the edition used to generate the audio track"""
        return self.src_ed

    def episode(self) -> str | None:
        """Return the episode used to generate the audio track"""
        return self.src_ed




@dataclass(slots=True)
class AudioSettings:
    format: str = "wav"

    def __str__(self) -> str:
        return f"        {'format':<16}: {self.format}"

