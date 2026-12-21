from dataclasses import dataclass
from typing import Literal


@dataclass
class Warp:
    enabled: bool = False
    matcher: Literal['knn', 'bf'] = 'knn'
    knn_ratio: float = .7
    max_distance_ratio: float = .2
    ref_frame: Literal['previous', 'next'] = 'next'
    f_no_ref: int = -1

    def __str__(self) -> str:
        return ", ".join(
            [
                f"enabled={'true' if self.enabled else 'false'}",
                f"matcher={self.matcher}",
                f"knn_ratio={self.knn_ratio:.02f}",
                f"max_distance_ratio={self.max_distance_ratio:.02f}",
                f"ref_frame={self.ref_frame}"
            ]
        )



# @dataclass
# class SceneWarp:
#     _frames: dict[int, Warp] = field(default_factory=dict)
#     _size: list[float, float] | None = None

#     def get(
#         self,
#         frame_no: int | None = None
#     ) -> dict[int, Warp] | None:
#         """Returns a frame's warp params
#         if frame_no is None, returns all warps
#         """
#         warps: list = []
#         if frame_no is None:
#             warps = self.get_all()

#         elif frame_no in self._frames:
#             warps = list([p.get(self._size) for p in self._frames.])

#         return warps if warps else None


#     def has_patches(self) -> bool:
#         return bool(len(self._frames.keys()) > 0)


#     def get_all(self) -> dict[int, list[Warp]] | None:
#         """Returns a list of warp parameters for each frame of the scene"""
#         d: dict[int, list[Warp]] = {}
#         for frame_no, l in self._frames.items():
#             d.update({frame_no: list([p.get(self._size) for p in l])})
#         return d


#     def add(self, frame_no, warp: Warp) -> None:
#         if not frame_no in self._frames:
#             self._frames[frame_no] = warp


#     def set_frame_size(self, size: list[int, int] | tuple[int, int]) -> None:
#         """Set the shape so that the get function returns absolute coordinates/size"""
#         self._size = size


#     def hash(self) -> str:
#         warp_str_list: list[str] = []
#         for frame_no, warp in self._frames.items():
#             parmas_str = ":".join(d.hash() for d in warp)
#             warp_str_list.append(f"{frame_no}={parmas_str}")
#         warp_list_str = ";".join(warp_str_list)
#         return calc_hash(warp_list_str)
