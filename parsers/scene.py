from __future__ import annotations
from warnings import warn

from hytils import darkgrey, yellow
from .db import DB
from .video_target import get_target_video

from .types.chapter import Chapter
from .types.effects import Effects
from .types.effect import Effect
from .types.scene import Scene
from .types.task import TaskName
from .types.video import ChapterVideo



def scene_id_str(scene: Scene) -> str:
    scene_id: str = (
        f"{scene['dst']['k_ch']}:{scene['no']:03}"
        if scene['dst']['k_ch'] in ('g_debut', 'g_fin')
        else f"{scene['dst']['k_ep']}:{scene['dst']['k_ch']}:{scene['no']:03}"
    )
    return scene_id



def scene_no_str(scene: Scene) -> str:
    if (
        ('dst' in scene and scene['dst']['k_ch'] == 'episode')
        or 'k_ch' in scene and scene['k_ch'] == 'episode'
    ):
        return f"{scene['no']:03}"

    return f"{scene['no']:02}"



def is_first_scene(scene: Scene) -> bool:
    return bool(scene is get_target_video(scene)['scenes'][0])



def is_last_scene(scene: Scene) -> bool:
    return bool(scene is get_target_video(scene)['scenes'][-1])



def calculate_scene_frame_count(scene: Scene) -> int:
    count: int = 0
    task_name: TaskName = scene['task'].name

    if task_name == 'initial':
        return scene['count']

    count = scene['dst']['count']
    if task_name in ('lr', 'sim', 'final', 'sim_lr'):
        ch_video: ChapterVideo = get_target_video(scene)

        if scene['dst']['k_ch'] in ('g_asuivre', 'g_doc'):
            count = scene['dst']['count']

        elif is_first_scene(scene):
            # print(lightcyan("first scene, avsync:"), ch_video['avsync'])
            if ch_video['avsync'] != 0:
                raise NotImplementedError("avsync not yet supported")
            count = scene['src'].primary_scene().count

        # Add silence if last scene of a chapter
        elif is_last_scene(scene):
            count += ch_video['silence'] if 'silence' in ch_video else 0

        # specific when using loop for replace
        elif scene['dst']['k_ch'] == 'episode':
            count = scene['src'].frame_count(exclude_loop=False)
            scene['dst']['count'] = count

    elif task_name in ('upscale', 'hr'):
        count = scene['src'].frame_count(exclude_loop=False)

        if scene['dst']['k_ch'] == 'episode':
            scene['dst']['count'] = count

        if is_first_scene(scene):
            if 'effects' in scene:
                effects: Effects = scene['effects']
                if e := effects.get_effect('loop_and_fadein'):
                    count += e.loop
                elif e := effects.get_effect('loop'):
                    count += e.loop

        elif is_last_scene(scene):
            # warn(red("calculate_scene_frame_count: debug last scene when in HR"))
            # pprint(scene)
            if 'effects' in scene:
                effects = scene['effects']
                if e := effects.get_effect('loop_and_fadeout'):
                    count += e.loop
                elif e := effects.get_effect('loop'):
                    count += e.loop

    else:
        warn(yellow(f"{task_name} is not used to calculate frame count"))


    print(darkgrey(f"calculate_frame_count: scene no. {scene['no']}, to produce:{count}"))
    # print(f"    when upscaling: {scene['src'].frame_count(exclude_loop=False)}")
    return count



def get_scene_from_frame_no(
    frame_no: int,
    k_ed: str,
    k_ep: str,
    k_ch: Chapter
) -> Scene | None:
    if 'scenes'not in DB[k_ep]['video'][k_ed][k_ch]:
        return None

    scenes: list[Scene] = DB[k_ep]['video'][k_ed][k_ch]['scenes']
    for scene in scenes:
        if scene is None:
            continue
        # print("%d in [%d; %d] ?" % (frame_no, scene['start'], scene['start'] + scene['count']))
        if scene['start'] <= frame_no < (scene['start'] + scene['count']):
            return scene

    # raise ValueError
    return None
