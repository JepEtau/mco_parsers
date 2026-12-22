from configparser import ConfigParser
import logging
from hytils import blue, lightgreen
from .directories import DIRECTORIES

from .types.scene import Scene
from .types.warp import Warp
from .scene import get_scene_from_frame_no
from .logger import parsers_logger as log




def parse_warp_file(k_ep_or_g:str) -> None:
    debug: bool = log.isEnabledFor(logging.DEBUG)
    debug = False
    if debug:
        log.debug(lightgreen(f"parse_warp_file: {k_ep_or_g}"))

    filepath: str = DIRECTORIES.config / k_ep_or_g / f"{k_ep_or_g}_warp.ini"
    config = ConfigParser()
    config.read(filepath)

    for k_section in config.sections():
        if debug:
            log.debug(blue(f"\tk_section:{k_section}"))
        if '.' not in k_section:
            raise ValueError("parse_warp_file: error, no edition,ep,chapter specified")
        k_ed, k_ep, k_chapter = k_section.split('.')

        for frame_no_str in config.options(k_section):
            frame_no = int(frame_no_str)
            warp = value_to_warp_params(config.get(k_section, frame_no_str).strip())

            # Get scene from frame no.
            scene: Scene = get_scene_from_frame_no(
                frame_no, k_ed=k_ed, k_ep=k_ep, k_ch=k_chapter
            )
            if scene is None:
                continue

            if 'warp' not in scene:
                scene['warp'] = {}
            scene['warp'][frame_no] = warp
            log.debug(warp)



def value_to_warp_params(properties_str: str) -> Warp:
    warp: Warp = Warp()

    properties = properties_str.strip().replace(' ', '').split(',')
    for property in properties:
        property_array_str: list[str] = property.split('=')
        property_name = property_array_str[0]
        value: str = property_array_str[1]

        if property_name == 'enabled':
            warp.enabled = bool(value == 'true')

        elif property_name == 'matcher':
            warp.matcher = value

        elif property_name == 'knn_ratio':
            warp.knn_ratio = float(value)

        elif property_name == 'max_distance_ratio':
            warp.max_distance_ratio = float(value)

        elif property_name == 'ref_frame':
            warp.ref_frame = value

    return warp



