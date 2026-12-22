from __future__ import annotations
from configparser import ConfigParser
from copy import deepcopy
import logging
import sys
import re
from pprint import pformat, pprint
import warnings

from hytils import darkgrey, green, lightcyan, lightgrey, orange, red

from .types.video import ChapterVideo
from .types.task import TASK_NAMES, TaskName
from .types.filter import Filter
from .types.scene import Scene

from .db import DB
from .helpers import nested_dict_set
from .scenes import scene_key
from .logger import parsers_logger as log


# ID used to identify stage
FILTERS_IDS = [
    'deinterlace',
    'pre_upscale',
    'sharpen',
    'upscale'
]



def parser_strip(data: str) -> str:
    for c in ['\"', ' ', '\n', '\r']:
        data = data.replace(c, '')
    return data



def clean_ffmpeg_filter(data: str) -> str:
    for c in ['\"', '\r', '\n', ' ']:
        data = data.replace(c, '')
    return data



def parse_filters(
    db_video,
    config: ConfigParser,
    k_section: str,
):
    """Only parse filters, no verifications.
    This is done when consolidating the scene
    """
    # if log.isEnabledFor(logging.DEBUG):
    #     print(lightcyan(f"Parse_filters:"))
    #     print(green(f"  section: {k_section}"))
    #     if k_section.startswith('filters'):
    #         for k_option in config.options(k_section):
    #             print(
    #                 green(f"\t{k_option} = "),
    #                 lightgrey(config.get(k_section, k_option))
    #             )

    # Find chapter and subchapter
    # k_section is filters_chapter[_subchapter]
    if (tmp := re.search(re.compile(r"^filters_([a-z_]+)[.]*([0-9]*)$"), k_section)):
        k_chapter = tmp.group(1)
    else:
        print(red(f"parse_filters: error: [{k_section}] is not a valid filter label"))
        sys.exit()

    for k_option in config.options(k_section):
        log.debug(f"[{k_section}] Filter name: {k_option}")

        # Convert filter str to a list of dict
        filters_str: str = config.get(k_section, k_option)

        if filters_str in config.options(k_section):
            log.debug(darkgrey(f"    alias to {filters_str}"))
            filters_str: str = config.get(k_section, filters_str)

        filters: list[str] = (
            clean_ffmpeg_filter(filters_str).split(';')
        )
        filters = list([f for f in filters if f != ''])
        scene_filters: dict[TaskName, Filter] = {}
        for f in filters:

            task_filter: Filter | None = None
            if (result := re.search(re.compile(r"^([a-z_]+):(.+)$"), f)):
                # if result.group(1) not in TASK_NAMES:
                #     raise ValueError(f"{result.group(1)} is not a valid task")
                task_filter = Filter(
                    task_name=result.group(1),
                    sequence=result.group(2)
                )

            elif (result := re.search(re.compile(r"^([a-z_]+)$"), f)):
                # May use yes-pattern or no-pattern in the previous regex
                # if result.group(1) not in TASK_NAMES:
                #     raise ValueError(f"{result.group(1)} is not a valid task")
                task_filter = Filter(
                    task_name=result.group(1),
                    sequence=''
                )

            else:
                # pprint(db_video)
                raise ValueError(f"Unrecognized filter: {f} (k_chapter: {k_chapter})")


            if task_filter.task_name not in TASK_NAMES:
                print(red(f"[W] {task_filter.task_name} is not a valid task name"))
                continue

            if task_filter.task_name is not None:
                scene_filters[task_filter.task_name] = task_filter
            else:
                print(f"TODO: rework filter: {k_section}")

        nested_dict_set(
            db_video,
            keys=(k_chapter, 'filters', k_option),
            o=scene_filters
        )

    if log.isEnabledFor(logging.DEBUG):
        log.debug(green(f"Finally: section {k_section}"))
        log.debug(pformat(db_video[k_chapter]['filters']))
        # if len(db_video[k_chapter]['filters']['default']) > 0:
        #     sys.exit()





def get_filters(scene: Scene) -> list[Filter]:
    debug: bool = False
    s_key: str = scene_key(scene)
    k_ed, k_ep, k_ch = scene['k_ed'], scene['k_ep'], scene['k_ch']
    ch_video: ChapterVideo = DB[k_ep]['video'][k_ed][k_ch]

    if debug:
        print(lightgreen(f"get filters from scene: {s_key}, start: {scene['start']}"))
        pprint(scene)

    if scene['filters_id'] == 'default':
        if debug:
            print(lightgrey(f"\tdefault filter"))
            # pprint(chapter_video['filters'])

        # This scene uses default filters. Use the one defined in the part
        if (
            'filters' not in ch_video
            and scene['task'].name not in ('initial', 'extract', 'lr', 'sim_lr', 'sim_hr')
        ):
            pprint(scene)
            raise ValueError(red(
                f"Error: {s_key}: no available filters for task \'{scene['task'].name}\'"
            ))

        try:
            filters = ch_video['filters']['default']
        except:
            if scene['task'].name == 'initial':
                return {}
            elif k_ch != 'doc':
                warnings.warn(red(f"Error: default filter is not defined but required by {s_key}"))
                return {}
                # pprint(scene)
                # sys.exit()

    elif isinstance(scene['filters_id'], str):
        if debug:
            print(yellow(f"custom filter: {scene['filters']}"))

        filters = deepcopy(ch_video['filters']['default'])

        # This scene uses a custom filter defined in the 'filters' struct in this part
        try:
            filters.update(ch_video['filters'][scene['filters_id']])
        except:
            print(red(f"\tdefined filters: {list(ch_video['filters'].keys())}"))
            print(orange(f"\tfallback: using default"))
            raise ValueError(red(f"Error: {s_key}, filter {scene['filters']} not found"))
            filters = ch_video['filters']['default']
    else:
        # This scene may default filters, but to be validated
        print(red(f"Error: no filters defined for {s_key}"))
        sys.exit()

    if debug:
        pprint(filters)
        raise NotImplementedError(f"it was filters for scene: {':'.join((k_ed, k_ep, k_ch))}")
    return filters



def do_watermark(scene: Scene) -> bool:
    return bool('watermark' in scene['filters'][scene['task'].name].sequence)

