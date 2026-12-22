from dataclasses import dataclass, field
from typing import Literal, TypedDict

from .chapter import Chapter
from .effects import Effects
from .geometry import ChapterGeometry
from .inputs import Inputs
from .scene import Scene
from .task import ProcessingTask



@dataclass(slots=True)
class ColorSettings:
    colorspace: str = "bt709"
    color_primaries: str = "bt709"
    color_trc: str = "bt709"
    color_range: str = "limited"



@dataclass
class OutputSettings:
    audio_format: str = 'wav'
    lang: Literal['fr', 'en'] = 'en'
    verbose: str ='-hide_banner -loglevel warning'
    color_range: str = 'tv'
    color_space: str ='bt709'
    film_tune: str ='-tune grain'
    pixel_format: str ='yuv420p'
    quality: str ='-c:v libx264 -preset slow -crf 15'
    tune: str ='-tune stillimage'



@dataclass
class VideoTrack:
    target: dict[Chapter, ChapterVideo] = field(default_factory=dict)



class VideoSrc(TypedDict):
    k_ed: str
    k_ep: str



class ChapterVideo(TypedDict):
    start: int
    end: int # Attention, this is the end+1 frame no.
    count: int

    scenes: list[Scene]
    effects: Effects

    # default geometry for scenes that have not geometry defined
    geometry: ChapterGeometry

    # used to sync audio and video: nb of frames to add before this chapter
    avsync: int

    # Add black frames after this chapter
    silence: int

    task: ProcessingTask
    inputs: Inputs

    # Default source when consolidating scenes
    default_src: VideoSrc

    # # Episode, chapter: used to avoid too many arguments
    # k_ep: str
    # k_ch: Chapter

    overwritten_scenes: dict[int, Scene]

