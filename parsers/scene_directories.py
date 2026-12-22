from pathlib import Path

from hytils import red
from parsers.filters import do_watermark

from .types.task import TaskName, TASK_NAMES
from .types.scene import Scene
from .directories import DIRECTORIES



task_to_dirname: dict[TaskName, str] = {
    'initial': '00_initial',
    'lr': '01_lr',
    'upscale': '02_upscaled',
    'hr': '03_hr',
    'final': '05_final',
}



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



def get_scene_dirname(scene: Scene, out: bool = False) -> tuple[str, str]:
    task_name: TaskName = scene['task'].name
    print(red(f"get_dirname: out:{out}, {task_name}"))
    if (
        out
        and task_name == 'lr'
        and not do_watermark(scene)
    ):
        return task_to_dirname['initial'], scene['filters']['initial'].hash

    # Use initial folder as the source
    if (
        task_name == 'lr'
        and not do_watermark(scene)
        or task_name == 'hr'
    ):
        return task_to_dirname['initial'], scene['filters']['initial'].hash


    index: str = 0
    try:
        index = TASK_NAMES.index(task_name)
    except:
        index = 0

    if index < 1:
        dirname = task_to_dirname[TASK_NAMES[0]]
    elif out:
        dirname: str = task_to_dirname[TASK_NAMES[index]]
    else:
        dirname: str = task_to_dirname[TASK_NAMES[index - 1]]

    return dirname, scene['filters'][task_name].hash




def get_scene_out_directory(scene: Scene) -> Path:
    raise DeprecationWarning
    task_name: TaskName = scene['task'].name
    dirname: str = task_to_dirname[task_name]
    cache_dir: Path = DIRECTORIES.cache
    s_no_str = scene_no_str(scene)

    if (
        scene['task'].name in 'lr'
        and not do_watermark(scene)
    ):
        return get_scene_cache_dir(scene) / task_to_dirname['initial']

    # Put all images in a single folder for 'génériques'
    if scene['k_ch'] in ('g_debut', 'g_fin'):
        return cache_dir / scene['k_ch'] / s_no_str / dirname

    if scene['k_ch'] in ('g_reportage', 'g_asuivre'):
        output_path = cache_dir / scene['k_ep'] / scene['k_ch'] / s_no_str / dirname

    if task_name == 'final' or do_watermark(scene):
        output_path = cache_dir / scene['dst']['k_ep'] / scene['dst']['k_ch'] / s_no_str / dirname

    elif task_name == 'initial':
        # Work in the src directory
        output_path = cache_dir / scene['k_ep'] / scene['k_ch'] / s_no_str / dirname

    else:
        # Work in the src directory
        raise NotImplementedError(red("changed src no format"))
        _s_no_str = scene_no_str(scene['src'])
        output_path = str(
            Path(cache_dir) /
            scene['k_ep'] /
            scene['k_ch'] /
            _s_no_str /
            dirname
        )
    return output_path

