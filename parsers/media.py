import sys
from warnings import warn
from denc import (
    open as open_media,
    MediaStream,
    VideoStream,
    VideoCodec
)

from hytils import lightgreen, red, yellow

from .logger import parsers_logger as log
from .types.task import ProcessingTask, TASK_NAMES
from .types.scene import Scene
from .scene import calculate_scene_frame_count
from .video_settings import VideoSettings




def extract_media_info_mco(media_filepath: str) -> MediaStream:
    try:
        media_info: MediaStream = open_media(media_filepath)
    except:
        return None

    # Patch metadata
    #   to remove "comment_" when the codec is DNxHD/DNxHR
    metadata: dict[str, str] = media_info.video.metadata
    for k in list(metadata.keys()).copy():
        k_lower = k.lower()
        if k_lower.startswith('comment_'):
            metadata[k_lower.replace("comment_", "")] = metadata[k]
        else:
            metadata[k_lower] = metadata[k]
        del metadata[k]

    return media_info



def ffmpeg_metadata(scene: Scene) -> list[str]:
    """Returns a list of params to be added to the FFmpeg
    command line"""
    has_effects: bool = (
        'effects' in scene.keys()
        and scene['effects'].has_effects()
    )
    vsettings: VideoSettings = scene['task'].video_settings

    metadata: list[str] = []
    if vsettings.codec == VideoCodec.DNXHR:
        metadata.extend(["-map_metadata", "-1"])
        if len(vsettings.metadata.keys()):
            for k, v in vsettings.metadata.items():
                if not k.startswith("comment_"):
                    k = f"comment_{k}"
                metadata.extend(["-metadata", f"{k}={v}"])

    else:
        if not has_effects:
            metadata.extend(["-map_metadata", "-1"])

        if len(vsettings.metadata.keys()):
            metadata.extend(["-movflags", "use_metadata_tags"])
            for k, v in vsettings.metadata.items():
                if k.startswith("comment_"):
                    k = k.replace("comment_", "")
                metadata.extend(["-metadata:s:v:0", f"{k}={v}"])
    return metadata



def is_up_to_date(scene: Scene, display_msg: bool = False) -> bool:
    task: ProcessingTask = scene['task']

    if TASK_NAMES.index(task.name) <= TASK_NAMES.index('hr'):
        for s in scene['src'].scenes():
            in_video_fp: str = s.in_scene['inputs'].progressive().filepath
            if not in_video_fp.exists():
                raise FileExistsError(red(f"Missing input file: {in_video_fp}"))

    out_video_fp = scene['task'].video_file
    check_metdata: bool = True

    # For g_doc patch because it's a pipeline which use
    if (
        scene['dst']['k_ch'] in ('g_doc', 'doc')
        and task.name in ('hr', 'upscale')
        and "mco_doc" in scene['filters'][task.name].sequence
    ):
        check_metdata = False

    if task.name in ('hr', 'upscale') and sys.platform == 'linux':
        check_metdata = False

    if out_video_fp.exists():
        dst_frame_count: int = calculate_scene_frame_count(scene)
        # dst_frame_count = scene['dst']['count']
        print(yellow(f"is_up_to_date: dst frame_count: {dst_frame_count}"))
        out_video_info: VideoStream| None =  None
        try:
            out_video_info = extract_media_info_mco(out_video_fp).video
            print(f"output scene file: {out_video_info.frame_count}")
            if out_video_info.frame_count != dst_frame_count:
                return False
        except:
            return False

        if out_video_info is None:
            return False

        if check_metdata:
            log.info("Is up to date")
            log.info(out_video_info.metadata)
            log.info(task.hash)
            out_hash: str = ""
            try:
                out_hash = out_video_info.metadata['hash']
            except:
                print(red("no hash in output video"))

            if out_hash != task.hash:
                print(yellow(f"hash differs: {out_hash}, should be {task.hash}"))
                return False

        if display_msg:
            print(lightgreen(f"      already rendered:"), str(out_video_fp))
        return True

    return False



def is_final_up_to_date(scene: Scene, display_msg: bool = False) -> bool:
    task: ProcessingTask = scene['task']

    if TASK_NAMES.index(task.name) <= TASK_NAMES.index('hr'):
        for s in scene['src'].scenes():
            in_video_fp = s.in_scene['inputs'].progressive().filepath
            if not in_video_fp.exists():
                raise FileExistsError(red(f"Missing input file: {in_video_fp}"))
    else:
        in_video_fp = task.in_video_file

    if not in_video_fp.exists():
        raise FileExistsError(red(f"{in_video_fp}: No such file or directory"))

    out_video_fp = task.video_file
    if not out_video_fp.exists():
        if display_msg:
            print(lightgreen(f"        render, reason:"), "output has not been generated yet")
        return False

    if in_video_fp.stat().st_mtime > out_video_fp.stat().st_mtime:
        if display_msg:
            print(lightgreen(f"        render, reason:"), "input is newer")
        return False

    try:
        out_video_info: VideoStream = extract_media_info_mco(out_video_fp).video
    except:
        return False

    log.debug(
        f"{yellow("scene:")} {calculate_scene_frame_count(scene)}, {yellow("rendered:")} {out_video_info['frame_count']}"
    )
    if out_video_info['frame_count'] != calculate_scene_frame_count(scene):
        return False

    log.debug(
        f"out metadata: {out_video_info['metadata']}, task hash: {task.hash}"
    )

    if task.name in ('lr', 'sim', 'upscale', 'hr', 'final'):
        try:
            out_hash: str = out_video_info['metadata']['hash']
        except:
            warn(red("no hash in output video"))
            return False

        if out_hash != task.hash:
            print(yellow(f"final: hash differs: {out_hash}, should be {task.hash}"))
            return False

    if display_msg:
        print(lightgreen(f"        already rendered:"), out_video_fp)
    return True



def get_fallback_in_video_fp(scene: Scene) -> str:
    task: ProcessingTask = scene['task']
    in_video_fp = task.in_video_file
    if not in_video_fp.exists():
        for _task_name in reversed(TASK_NAMES):
            if _task_name not in task.fallback_in_video_files:
                continue
            in_video_fp = task.fallback_in_video_files[_task_name]
            if _task_name == 'hr' or in_video_fp.exists():
                break
    return in_video_fp



