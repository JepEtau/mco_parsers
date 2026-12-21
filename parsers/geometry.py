from __future__ import annotations
from dataclasses import dataclass, field
import re
import configparser
from pprint import pprint

from hytils import green, lightcyan, lightgreen, lightgrey, red

from .db import DB
from .chapter import all_chapter_keys
from .directories import DIRECTORIES
from .hash import calc_hash
from .video_settings import VIDEO_SETTINGS

from .types.geometry import (
    ConvertTo43Params,
    TransformationValues,
    ChapterGeometry,
    DetectInnerRectParams,
)
from .types.src_scene import SrcScene
from .types.video import ChapterVideo



def dimensions_from_crop(
    in_w: int,
    in_h: int,
    crop: tuple[int, int, int, int]
) -> tuple[int, int, int, int, int, int]:
    c_t, c_b, c_l, c_r = crop
    c_w = in_w - (c_l + c_r)
    c_h = in_h - (c_t + c_b)
    return c_t, c_b, c_l, c_r, c_w, c_h



def split_pad(total: int) -> tuple[int, int]:
    # Le 1er côté reçoit le pixel en trop (comme int(total/2 + 0.5), total >= 0)
    first = (total + 1) // 2
    return first, total - first



def calculate_transformation_values(
    in_w: int,
    in_h: int,
    out_w: int,
    params: ConvertTo43Params,
    debug: bool = False
):
    # Returns the values which will be used when resizing/cropping/padding an image
    out_h = params.final_height
    scene_w = params.scene_width

    # (1) Crop
    c_t, c_b, c_l, c_r, c_w, c_h = dimensions_from_crop(in_w, in_h, params.crop)
    if debug:
        print(lightgrey(f"\t-> cropped size ({c_w}, {c_h}). Crop values: [{c_t}, {c_b}, {c_l}, {c_r}]"))

    # (2) Resize image: calculate new dimensions
    if scene_w < 0:
        # Calculate target width because we ignore the scene width
        # This is useful when "simulating" the process among all scenes from
        # an episode to calculate the maximum width we can use
        # to generate the episode
        fit_to_width = False
        keep_ratio = True
    else:
        fit_to_width = params.fit_to_width
        keep_ratio = params.keep_ratio

    crop_2: tuple[int, int, int, int] | None = None
    err_borders: tuple[int, int, int, int] | None = None
    resized_h_debug = None
    resized_w_debug = None

    # (2) Resize
    if keep_ratio and fit_to_width:
        # (2a) & (2c)

        # Use the scene width to calculate new height, then crop to final height
        if debug:
            print(green(f"\tKeep ratio, fit to part width {scene_w}"))
        resized_w, resized_h = scene_w, int(float(c_h * scene_w) / float(c_w))
        if debug:
            print(lightgrey(f"\t-> resized ({resized_w}, {resized_h})"))

        if resized_h < out_h:
            # Warning: add top/bottom borders to inform the user
            # that the input image height is less than than the final height
            # i.e. upscale rather than downscale
            print(red("\t-> Error: height is < final_height, add green padding"))
            err_border_top = int(((out_h - resized_h) / 2) + 0.5)
            err_border_bottom = out_h - (resized_h + err_border_top)
            err_borders = [err_border_top, err_border_bottom, 0, 0]
            # Recalculate resized_height (debug)
            resized_h_debug = resized_h + sum(err_borders)

        elif resized_h > out_h:
            # (3b)
            print(lightgrey(f"\t-> 2nd crop: height ({resized_h} -> {out_h})"))
            crop_2_top, crop_2_bottom = split_pad(resized_h - out_h)
            crop_2 = (crop_2_top, crop_2_bottom, 0, 0)
            # Recalculate resized_height (debug)
            resized_h_debug = resized_h - sum(crop_2)

    elif keep_ratio and not fit_to_width :
        # Use the height to calculate new width, then crop to final width
        if debug:
            print(green(f"\tkeep ratio, fit to final height ({out_h})"))
        resized_w, resized_h = int(((c_w * out_h) / float(c_h)) / 2) * 2, out_h
        if debug:
            print(lightgrey(f"\t-> resized ({resized_w}, {resized_h})"))

        if resized_w < scene_w:
            # Error: add borders because the resized image has its width
            #   less than the scene width
            if debug:
                print(red("\t-> Error: width is < final_width, add white padding"))
            err_border_left = int(((scene_w - resized_w) / 2) + 0.5)
            err_border_right = scene_w - (resized_w + err_border_left)
            err_borders = [0, 0, err_border_left, err_border_right]
            # Recalculate width for debug
            resized_w_debug = resized_w + sum(err_borders)

        elif resized_w > scene_w:
            # (3a)
            if debug:
                print(lightgrey(f"\t-> 2nd crop: width {resized_w} -> {scene_w}"))
            crop_2_left = int(float(resized_w - scene_w) / 2 + 0.5)
            crop_2_right = (resized_w - scene_w) - crop_2_left
            crop_2 = [0, 0, crop_2_left, crop_2_right]
            # Recalculate width for debug
            resized_w_debug = resized_w - sum(crop_2)

    elif not keep_ratio and fit_to_width:
        # Adjust the image to the scene width and final height
        if debug:
            print(green(f"\tDo not keep ratio, fit to part width and final height ({scene_w}, {out_h})"))
        resized_w, resized_h = scene_w, out_h
        if debug:
            print(lightgrey(f"\t-> resized to ({resized_w}, {resized_h})"))

    elif not keep_ratio and not fit_to_width:
        # Erroneous
        raise ValueError(red("Error: no valid values for keep_ratio/fit_to_width"))

    # (4) Add borders to the cropped & resized image
    border_left, border_right = split_pad(out_w - scene_w)

    # Verifications (debug)
    resized_w_debug = resized_w if resized_w_debug is None else resized_w_debug
    resized_h_debug = resized_h if resized_h_debug is None else resized_h_debug
    # Verify resized dimensions (debug)
    if resized_w_debug != scene_w or resized_h_debug != out_h:
        raise ValueError(
            f"Error: resizing: ({resized_w_debug}, {resized_h_debug}), expecting ({scene_w}, {out_h})"
        )
    # Verify final dimensions (debug)
    if (resized_w_debug + border_left + border_right) != out_w or resized_h_debug != out_h:
        raise ValueError(
            f"Error: final: ({resized_w_debug}, {resized_h_debug}), expecting ({scene_w}, {out_h})"
        )

    transformations = TransformationValues(
        crop=[c_t, c_b, c_l, c_r],
        resize_to=[resized_w, resized_h],
        crop_2=crop_2,
        borders=[border_left, border_right],
        out_size=[out_w, out_h],
        err_borders=err_borders,
    )
    if debug:
        print(lightcyan("transformations:"))
        pprint(transformations)
        print(lightcyan("-----------------------------"))

    return transformations



@dataclass
class SceneGeometry:
    keep_ratio: bool = True
    fit_to_width: bool = False
    crop: list[int, int, int, int] = field(default_factory=list)
    use_default: bool = False
    chapter: ChapterGeometry = field(default_factory=ChapterGeometry)
    detection_params: DetectInnerRectParams = field(
        default_factory=DetectInnerRectParams
    )
    custom_detection_params: bool = False
    use_autocrop: bool = False
    autocrop: list[int, int, int, int] = field(default_factory=list)

    def __post_init__(self):
        # top, bottom, left, right
        self.crop = [0, 0, 0, 0]
        self.autocrop = [0, 0, 0, 0]
        self._defined: bool = False
        self._in_size: tuple[int, int] | None = None
        self.transformation: TransformationValues | None = None
        self.final_width, self.final_height = VIDEO_SETTINGS['final'].size


    @property
    def defined(self) -> bool:
        return self._defined


    @defined.setter
    def defined(self, defined) -> None:
        self._defined = defined


    def get_crop(self) -> list[int, int, int, int]:
        """ top, bottom, left, right
        """
        crop_values: list[int, int, int, int] = (
            self.autocrop
            if self.use_autocrop
            else self.crop
        )
        return crop_values


    def max_width(self) -> int:
        # Maximum width this scene can have. Width of the resized crop rectangle
        c_t, c_b, c_l, c_r = self.get_crop()
        c_h, c_w = self._in_size[0] - (c_t + c_b), self._in_size[1] - (c_l + c_r)
        return int(c_w * self.final_height / c_h)


    def set_in_size(self, in_size: tuple[int, int]) -> None:
        """(h, w)
        """
        self._in_size = in_size


    def calculate_transformation(self, ch_width: int | None = None) -> TransformationValues | None :
        to_43_params: ConvertTo43Params = ConvertTo43Params(
            crop=self.get_crop(),
            keep_ratio=self.keep_ratio,
            fit_to_width=self.fit_to_width,
            final_height=self.final_height,
            scene_width=self.chapter.width if ch_width is None else ch_width,
        )

        if self._in_size is None:
            raise ValueError(red("missing input size"))

        self.transformation = None
        try:
            self.transformation = calculate_transformation_values(
                in_w=self._in_size[1],
                in_h=self._in_size[0],
                out_w=self.final_width,
                params=to_43_params,
                debug=False
            )
        except:
            pass

        return self.transformation


    def is_erroneous(self):
        return bool(
            self.transformation is None
            or self.transformation.err_borders is not None
        )


    def hash(self) -> str:
        params: str = f"{self.keep_ratio};{self.fit_to_width}"
        if self.use_autocrop:
            params += ";ac," + ','.join(list(
                map(str, (
                    self.detection_params.do_add_borders,
                    self.detection_params.morph_kernel,
                    self.detection_params.erode_kernel,
                    self.detection_params.erode_iterations,
                    self.detection_params.do_add_borders,
                ))
            ))
        else:
            params += f";{','.join(list(map(str, self.crop)))}"
        params += f";{self.chapter.width}"
        return calc_hash(params)



# n'utilise pas le no. de plan car en cas de modification de la
# liste des plans (ajout ou suppression), il pourrait y avoir des décalages
# le no. de plan est retrouvable par les parsers depuis le no. de trame
# et plus rapide encore lorsque la partie est spécifiée; lors de l'écriture automatique
# par l'éditeur, le no. de trame correspond à la 1ere trame du plan

def parse_geometry_file(k_ep_or_g: str, k_ch: str = '') -> None:
    """ Parse configuration file which list the crop coordinates for each scene.
    TODO: it uses the first frame of a scene to identify the scene rather the index, so that
    a modification of scenes will not break anything
    """
    verbose = False
    if verbose:
        print(lightgreen(f"parse_geometry_file: {k_ep_or_g}"))

    # Open configuration file
    if k_ch in ('g_asuivre', 'g_doc'):
        # raise ValueError(f"k_ep_or_g: {k_ep_or_g}, k_ch: {k_ch}")
        ch_video = DB[k_ep_or_g]['video']['target'][k_ch]
        _k_ed, _k_ep, _k_ch, _ = ch_video['scenes'][0]['src'].primary_scene()['k_ed_ep_ch_no']
        filepath = DIRECTORIES.config / _k_ep / f"{_k_ep}_geometry.ini"

    else:
        filepath = DIRECTORIES.config / k_ep_or_g / f"{k_ep_or_g}_geometry.ini"

    if not filepath.exists():
        return


    # Parse the geometry file
    config = configparser.ConfigParser()
    config.read(filepath)
    for section in config.sections():
        if section not in all_chapter_keys():
            continue
        if verbose:
            print(f"parse_geometry_file: chapter: {section}")

        # Get db target video
        ch_video: ChapterVideo
        if k_ep_or_g in ('g_debut', 'g_fin'):
            ch_video = DB[k_ep_or_g]['video']
        else:
            if section not in DB[k_ep_or_g]['video']['target']:
                DB[k_ep_or_g]['video']['target'][section] = {'scenes': []}
            ch_video = DB[k_ep_or_g]['video']['target'][section]

        # for each option
        for k_str in config.options(section):
            if verbose:
                print(f"\t\tk_str=[{k_str}]")

            if k_str == 'width' and section in all_chapter_keys():
                ch_video['geometry'] = ChapterGeometry(
                    int(config.get(section, 'width'))
                )

            if result := re.search(re.compile(r"(\d{3})_([afkjs])_(ep\d{2})_([a-z_]+)_(\d{3})"), k_str):
                scene_no: int = int(result.group(1))
                k_ed_src: str = result.group(2)
                k_ep_src: str = result.group(3)
                k_ch_src: str = result.group(4)
                scene_no_src: int = int(result.group(5))

                src_ch_video = DB[k_ep_src]['video'][k_ed_src][k_ch_src]
                try:
                    src_scene: SrcScene = src_ch_video['scenes'][scene_no_src]
                except:
                    # 2025-08-29
                    #   disable this to avoid too many messages when using dsr/replace tool

                    # print(red(f"exception: parse_geometry_file: {k_ep_or_g}:{section}:{scene_no}"))
                    # print(red(f"    src scene: {k_ep_src}:{k_ed_src}:{k_ch_src}:{scene_no_src}"))
                    pass
                # try:
                #     scene: Scene = ch_video['scenes'][scene_no]
                # except Exception as e:
                #     print(red(f"exception: parse_geometry_file: {k_ep_or_g}:{section}:{scene_no}"))
                #     pass
                # src_scene: Scene = scene['src'].primary_scene().in_scene
                # if (
                #     src_scene['k_ed'] != k_ed_src
                #     or src_scene['k_ep'] != k_ep_src
                #     or src_scene['k_ch'] != k_ch_src
                #     or src_scene['no'] != scene_no_src
                # ):
                #     if verbose:
                #         print(yellow(f"not the primary scene: [{k_str}]"))
                #         print(f"{src_scene['k_ed']} vs {k_ed_src}")
                #         print(f"{src_scene['k_ep']} vs {k_ep_src}")
                #         print(f"{src_scene['k_ch']} vs {k_ch_src}")
                #         print(f"{src_scene['no']} vs {scene_no_src}")
                #         pprint(scene)
                #         raise
                #     continue

                properties = config.get(section, k_str)
                try:
                    src_scene['geometry'] = get_geometry_from_properties(properties)
                except:
                    # 2025-08-29 disable info to avoid too many messages
                    # print(red(f"failed getting geometry or assign to src scene: {scene_no_src}"))
                    pass

        for scene in ch_video['scenes']:
            if 'geometry' not in scene:
                scene['geometry'] = SceneGeometry(use_default=True)

        if 'geometry' not in ch_video:
            ch_video['geometry'] = ChapterGeometry()

    if verbose and k_ep_or_g == 'g_doc':
        pprint(ch_video)
        raise


def get_geometry_from_properties(properties_str: str) -> SceneGeometry:
    geometry: SceneGeometry = SceneGeometry()

    properties = properties_str.strip().replace(' ', '').split(',')
    for property in properties:
        property_array_str: list[str] = property.split('=')
        property_name = property_array_str[0]
        value: str = property_array_str[1]

        if property_name == 'keep_ratio':
            geometry.keep_ratio = bool(value == 'true')
            geometry.defined = True

        elif property_name == 'fit_to_width':
            geometry.fit_to_width = bool(value == 'true')
            geometry.defined = True

        elif property_name == 'crop':
            # crop: x0, y0, x1, y1
            crop = list(map(int, value.split(':')))
            geometry.crop = list([max(0, v) for v in crop])
            geometry.defined = True

        # Inner rect detection
        elif property_name == 'detection_params':
            # threshold_min, morph_kernel_radius, erode_kernel_radius, erode_iterations
            if value != "default":
                values = value.split(':')
                geometry.detection_params.threshold_min = int(values[0])
                geometry.detection_params.morph_kernel = int(values[1])
                geometry.detection_params.erode_kernel = int(values[2])
                geometry.detection_params.erode_iterations = int(values[3])
            # else:
            #     print(yellow(f"use default detection params"))

        elif property_name == 'autocrop':
            # crop: x0, y0, x1, y1
            geometry.autocrop = list(map(int, value.split(':')))

        elif property_name == 'use_autocrop':
            geometry.use_autocrop = bool(value == 'true')

        elif property_name == 'default':
            # Use a global default crop value
            geometry.use_default = bool(value == 'true')

        elif property_name == 'detection_params':
            geometry.custom_detection_params = not bool(value == 'default')

    return geometry





