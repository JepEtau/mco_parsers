from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Literal, get_args

if TYPE_CHECKING:
    from ..video_settings import VideoSettings



TaskName = Literal[
    'deinterlace',  # progressive
    'initial',      # ?

    # h264/yuv420p for scene detection,
    'extract',

    # extract scenes from progressive, used to test upscale
    'lr',

    # simulate the final episode: in lr to fasten the tests
    'sim_lr',

    # sim:
    # - Use the deinterlaced video
    # - resize to 1080p (1440x1080)
    # - add the effects (overlay)
    'sim',

    # Upscale and generate a 1080p image for comparisons
    'upscale',

    # Create n upscale version without replace and dsr
    'dsr',

    # Create video clips to be stabilized
    'hr',

    # Stabilize video, external tool
    'st',

    # Temporal fix
    #   get the video from stabilized or hr if not stabilized
    #   and apply some temporal filtering
    #     - open tf and compare metadata to st modified date
    #     - apply filter if st changed
    #     - test modified date: hr < st < tf
    'tf',

    # Color grading, external tool
    'cg',

    # Finalize: geometry, fading
    'final',

    # virtual task name to use vsettings for comparisons
    'compare',
]

TASK_NAMES: list[TaskName] = get_args(TaskName)



task_to_dirname: dict[TaskName, str] = {
    'initial': '00_initial',
    'lr': '01_lr',
    'upscale': '02_upscaled',
    'hr': '03_hr',
    'final': '05_final',
}



filter_name_to_dirname: dict[str, TaskName] = {
    'initial': 'initial',
    'lr': 'lr',
    'upscale': 'upscaled',
    'dsr': 'dsr',
    'hr': 'hr',
    'final': 'final',
}



@dataclass
class ProcessingTask:
    name: TaskName
    hash: str = ''
    concat_file: Path = Path()
    video_file: Path = Path()
    do_generate: bool = True
    video_settings: VideoSettings | None = None
    in_video_file: Path = Path()
    fallback_in_video_files: dict[TaskName, Path] = field(default_factory=dict)

