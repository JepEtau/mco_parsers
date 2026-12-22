from typing import TypedDict

from .task import TaskName, ProcessingTask


class RefScene(TypedDict):
    no: int
    start: int
    count: int



class Scene(TypedDict):
    # This type decsribes a scene
    # Some variables are not defined in the list of src scenes but are set
    # when a scene is copied from src list to the target list.

    k_ed: str
    k_ep: str
    k_ch: Chapter

    # Scene no. start frame no. and frame count of this scene
    no: int
    start: int
    count: int
    # to_decode is used when decimate, otherwise use count
    to_decode: int

    # Filters: this is the processing chain for this scene. Once consolidated,
    # this variable specifies a list of filters for each frame
    filters: dict[TaskName, Filter]
    # If specified (i.e. not 'default'), this scene uses another chain defined in the
    # ini file of the edition/episode/chapter
    filters_id: str

    task: ProcessingTask

    # This structure defines the destination of this scene. It is automatically set
    # when consolidating the scene.
    # This also permits to use a scene from an episode/chapter to another one
    #   e.g. from 'to_follow' to 'episode' and vice-versa.
    # It is defined only in the 'target' list of scenes
    # 2023-06-14: replacement is currently not validated
    dst: dict

    # This struct defines the src scene uses to generate this one.
    # When processing this scene, it uses the k_ed:k_episode:k_chapter:scene specified by this variable
    # e.g. we can use a scene from another edition if not available in this one
    # if a list of segments has to be specified, they shall use the same episode/chapter/scene no.
    src: SrcScenes

    ref: RefScene

    # Dust and scratch removal
    dsr: SceneDsr

    # list of frames to replace
    replace: dict[int, int]

    # List of parameters used to warp some frames
    warp: dict[int, Warp]

    # contains parameters to stabilize.
    stabilize: StabilizeParams

    # geometry applied to this. After consolidation, it contains
    # the width of the dst chapter.
    geometry: SceneGeometry

    # Video effect: fade in / fade out / loop and fade out
    # historic: only the first effect is used. Do not rembebr why defined as a list...
    effects: Effects


    # The following variables are set by the script when 'consolidating' the target scene
    # i.e. specifies all variables to generate images

    # struct which define the the input file
    inputs: Inputs

    last_step: dict
        # 'hash'
        # 'step_no'
        # 'step_edition' : indicates which is the latest step to generate frames
        #                   used by the video editor

    # path to the file which contains all hashes for this episode
    hash_log_file: str

    # Path of the cache directory for this scene
    cache: str

    # List of unique frames to generate this scene
    # This is usefull to optimize some tasks
    # the generated files have to use this list and replace directory, filenames
    in_frames: Any

    # This list contains the frames used to generate a clip after processing
    out_frames: list[str | int]



class DstScene(TypedDict):
    k_ep: str
    k_chapter: str
