




from dataclasses import dataclass


@dataclass(slots=True)
class ConvertTo43Params:
    # Initial crop:
    #   this crop is calculated before (external tool)
    #   manually or using an autocrop tool
    crop: tuple[int, int, int, int] | None
    # Keep ratio when resizing
    keep_ratio: bool
    # If true, crop top/bottom borders once image resized
    fit_to_width: bool
    # Final height is usually 1080px (fullHD)
    final_height: int
    # Scene width must be less than or equal to 4/3 of final_height
    scene_width: int
    # TODO: add a flag to allow upscaling this frame




@dataclass(slots=True)
class TransformationValues:
    # 1) crop: [top, bottom, left, right]
    crop: tuple[int, int, int, int]
    # 2) resize to [w, h]
    resize_to: tuple[int, int]
    # 3) crop_2
    crop_2: tuple[int, int, int, int] | None
    # 4) pad [left, right]
    borders: tuple[int, int]

    # unused ?
    out_size: tuple[int, int]

    # Add borders to indicate that something wrong happened
    err_borders: tuple[int, int, int, int] | None



@dataclass
class ChapterGeometry:
    width: int = 1440



@dataclass(slots=True)
class DetectInnerRectParams:
    threshold_min: int = 10
    morph_kernel: int = 3
    erode_kernel: int = 5
    erode_iterations: int = 1
    do_add_borders: bool = True

    # --- Seuil de repli (valeur d'origine : 15) ---
    min_brightness: float = 15.0

    # --- Expérimentations : contraste ---
    do_auto_contrast: bool = False
    auto_contrast_below: float = 40.0      # appliqué si la luminosité moyenne < ce seuil
    auto_contrast_clip_percent: float = 1.0
    auto_contrast_gain_only: bool = True   # True : beta = 0 (les 0 du padding restent à 0)
    auto_contrast_max_gain: float = 8.0    # évite d'amplifier le bruit sur les images quasi noires
    stats_on_valid_area: bool = False      # luminosité/contraste calculés hors pixels à 0

    # --- Expérimentation : choix du contour ---
    use_largest_contour: bool = False      # False : comportement d'origine (dernier contour)

