from dataclasses import dataclass
from typing import Any, Literal
from parsers.hash import calc_hash


EffectName = Literal[
    'fadein',
    'fadeout',
    'loop',
    'loop_and_fadein',
    'loop_and_fadeout',
    'overlay'
    'watermark',
    'zoom_in',
    'zoom_out',

    # Extend by looping on 1st/last frame: used by doc
    'se_loop',
    'title',
    'decimate',
    'decimate_2',
    'replace_by_loop',
]



@dataclass
class Effect:
    name: EffectName
    f_ref: int = 0
    start: int = 0
    loop: int = 0
    fade: int = 0
    zoom_factor: float = 0
    extra_param: Any | None = None

    def hash(self) -> str:
        params: str = ",".join([
            str(v) for k, v in self.__dict__.items() if k != 'extra_param'
        ])
        _params: str = ""
        if isinstance(self.extra_param, list | tuple):
            _params = ",".join(map(str, self.extra_param))
        elif isinstance(self.extra_param, dict):
            _params = ",".join(f"{k}:{v}" for k, v in self.extra_param.items())
        elif self.extra_param is not None:
            _params = str(self.extra_param)
        params += f",{_params}" if params else ""
        return calc_hash(params)

