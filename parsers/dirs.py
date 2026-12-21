from pathlib import Path

from .types.task import TaskName
from .types.scene import Scene
from .directories import DIRECTORIES


def get_scene_cache_dir(scene: Scene, compare: bool = False) -> Path:
    task_name: TaskName = scene['task'].name
    cache_dir = (
        DIRECTORIES.cache.root
        if 'dst' not in scene or scene['dst']['k_ch'] != 'doc'
        else DIRECTORIES.cache.doc
    )
    k_ch_dst: str = scene['dst']['k_ch'] if 'dst' in scene else scene['k_ch']

    # Put all images in a single folder for start/end credits

    if k_ch_dst in ('g_debut', 'g_fin'):
        return cache_dir / k_ch_dst

    _folder = scene['dst']['k_ep'] if 'dst' in scene else scene['k_ep']
    if k_ch_dst in ('g_asuivre', 'g_doc'):
        # if out:
        #     return str(
        #         Path(cache_dir) /
        #         scene['k_ep'] /
        #         k_ch_dst /
        #         f"{scene['no']:03}"
        #     )
        return cache_dir / _folder / k_ch_dst / f"{scene['no']:03}"

    if k_ch_dst == 'doc':
        if task_name == 'initial':
            if 'dst' in scene:
                return cache_dir / scene['dst']['k_ep']
            else:
                # Extract doc for scene identification (src scene)
                return cache_dir / scene['k_ep'] / f"ed_{scene['k_ed']}"
        else:
            return cache_dir / _folder

    # # If last task is geometry, use the dst structure
    # if task_name == 'final':
    #     output_path: str = str(
    #         Path(cache_dir) /
    #         scene['dst']['k_ep'] /
    #         k_ch_dst /
    #         f"{scene['no']:03}"
    #     )

    _folder: str = scene['dst']['k_ep'] if 'dst' in scene else scene['k_ep']
    if task_name in ('initial', 'extract'):
        # Work in the src directory
        directory = (
            cache_dir / _folder / f"ed_{scene['dst']['k_ed'] if 'dst' in scene else scene['k_ed']}"
        )

    elif task_name == 'lr':
        directory = cache_dir / _folder / f"{"lr_compare" if compare else "lr"}"

    elif task_name == 'upscale':
        # Work in the src directory
        directory = cache_dir / _folder / task_name / f"{scene['no']:03}"

    else:
        # Otherwise, use the src directory
        #  because these frames are used by multiple episodes
        directory = cache_dir / _folder

    return directory
