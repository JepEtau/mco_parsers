from __future__ import annotations
from typing import Any
from hytils import red

from .scene import Scene
from .effects import Effects




class SrcScene:
    """This class is used to defined src scene in target scenelist
        It contains a pointer to the original scene ep/ed/chapter/scenes/scene_no
    """

    def __init__(
        self,
        in_scene: Scene,
        start: int,
        count: int,
        k_ed_ep_ch_no: tuple[str, str, str, int],
        effects: Effects | None,
    ):
        self.__dict__.update({
            'k_ed_ep_ch_no': k_ed_ep_ch_no,
        })
        self._start: int = start
        self._count: int = count
        self._effects: Effects | None = effects
        self._k_ed_ep_ch_no: tuple[str, str, str, int] = k_ed_ep_ch_no

        # scene is the original scene
        self._in_scene: Scene = in_scene

        if in_scene is not None and 'effects' in in_scene is not None:

            # Point to the effects of the original scene
            if effects is None:
                self._effects: Effects = in_scene['effects']
            else:
                for e in in_scene['effects'].effects:
                    self.effects.append(e)


    def __getitem__(self, key: str) -> Any:
        if key in ('start', 'count', 'effects', 'scene'):
            raise ValueError(red(f"replace by attribute: {key}"))
        return getattr(self, key)


    def update(self, values: dict[str, Any]) -> None:
        keys = list(values.keys())
        if 'start' in keys or 'count' in keys or 'scene' in keys:
            raise ValueError("not allowed to access")
        self.__dict__.update(values)


    @property
    def k_ed_ep_ch_no(self) -> tuple[str, str, str, int]:
        return self._k_ed_ep_ch_no


    @property
    def count(self) -> int:
        return self._count


    @count.setter
    def count(self, v: int) -> None:
        self._count = v


    @property
    def start(self) -> int:
        return self._start


    @start.setter
    def start(self, v: int) -> None:
        self._start = v


    @property
    def to_decode(self) -> int:
        v = self._count
        if (
            self.in_scene is not None
            and 'effects' in self.in_scene
            and self.in_scene['effects'] is not None
        ):
            effects: Effects = self.in_scene['effects']
            if e := effects.get_effect(name='decimate'):
                if self._count != self.in_scene['count']:
                    # print(self._count)
                    # pprint(self.in_scene)
                    # raise
                    factor: int = e.extra_param[0]
                    # e.extra_param[1] = v
                    return int((v - 0.5) * factor / (factor - 1))
                else:
                    return self.in_scene['to_decode']
        return v


    @property
    def in_scene(self) -> Scene:
        """Returns the scene specific to an edition.
        It's used to generate a 'source' scene which can use
        the full or a partial length of this scene
        """
        return self._in_scene


    def set_initial_scene(self, scene: Scene) -> None:
        self._in_scene = scene


    @property
    def effects(self) -> Effects | None:
        return self._effects


    @effects.setter
    def effects(self, effects: Effects) -> None:
        self._effects = effects


    def to_dict(self) -> dict:
        class_dict = {
            k: v for k, v in self.__dict__.items()
            if k not in ('scene', '_scene')
        }
        class_dict['count'] = self.count
        class_dict['to_decode'] = self.to_decode
        return class_dict


    def __repr__(self):
        class_dict = {k: v for k, v in self.__dict__.items() if k not in ('scene', '_scene', '_in_scene')}
        class_dict['count'] = self.count
        class_dict['to_decode'] = self.to_decode
        if self.in_scene is None:
            class_dict['scene'] = "None"
        else:
            ed_scene = self.in_scene
            class_dict['scene'] = (
                "{" + f"{ed_scene['k_ed']}:{ed_scene['k_ep']}:{ed_scene['k_ch']}:{ed_scene['no']}..." + "}"
            )
        class_str = "\n        {\n"
        class_str += "\n".join([f"            \'{k}\': {v}" for k, v in class_dict.items()])
        class_str += f"\n            \'_in_scene\'\n:"
        class_str += "\n".join([f"                \'{k}\': {v}" for k, v in self._in_scene.items()])
        class_str += "\n        }"
        return class_str


