from dataclasses import dataclass, field

from hytils import red
from .scene import Scene
from .src_scene import SrcScene
from .effects import Effects
from .effect import Effect, EffectName
from .task import TaskName
from .warp import Warp


@dataclass
class SrcScenes:
    _scenes: list[SrcScene] = field(default_factory=list)

    def add_scene(
        self,
        k_ed: str,
        k_ep: str,
        k_ch: Chapter,
        no: int,
        start: int,
        count: int,
        effects: Effects = None,
    ) -> None:
        from ..db import DB
        _scene = None
        try:
            _scene: Scene = DB[k_ep]['video'][k_ed][k_ch]['scenes'][no]
        except:
            # print(f"no scene for {':'.join((k_ed, k_ep, k_ch, str(no)))}")
            pass

        if _scene is not None:
            start = _scene['start'] if start == -1 else start
            count = (
                (_scene['count'] - (start - _scene['start']))
                if count == -1
                else count
            )

        src_scene: SrcScene = SrcScene(
            in_scene=_scene,
            start=start,
            count=count,
            k_ed_ep_ch_no=(k_ed, k_ep, k_ch, no),
            effects=effects,
        )
        self._scenes.append(src_scene)


    def scenes(self) -> list[SrcScene]:
        return self._scenes


    def last_scene(self) -> SrcScene:
        return self._scenes[-1]


    def get_dependencies(self) -> dict[str, set[str]]:
        """returns a dict of ed, ep
        """
        dependencies: dict[str, set[str]] = {}
        for scene in self._scenes:
            k_ed, k_ep = scene['k_ed_ep_ch_no'][:2]
            if k_ed not in dependencies:
                dependencies[k_ed] = set()
            dependencies[k_ed].add(k_ep)
        return dependencies


    def _consolidate_scene(self, src_scene: SrcScene) -> None:
        k_ed, k_ep, k_ch, no = src_scene['k_ed_ep_ch_no']
        from parsers.db import DB
        try:
            _src_scene: Scene = DB[k_ep]['video'][k_ed][k_ch]['scenes'][no]
        except:
            # pprint(db[k_ep]['video'][k_ed][k_ch]['scenes'])
            raise ValueError(red(f"cannot access to scene no. {src_scene['k_ed_ep_ch_no']}"))

        start: int = (
            _src_scene['start'] if src_scene.start == -1 else src_scene.start
        )
        count: int = src_scene.count
        if count == -1:
            count = _src_scene['count'] - (start - _src_scene['start'])

        if count < -1:
            count = abs(count)
            start = _src_scene['start'] + _src_scene['count'] - count

        src_scene.set_initial_scene(_src_scene)
        src_scene.start = start
        src_scene.count = count

        # if k_ch == 'g_fin':
        #     print(f"to scene")
        #     pprint(src_scene)
        #     sys.exit()


        if src_scene.effects is not None:
            effects: Effects = src_scene.effects
            for e in effects.effects:
                if e.name == 'blend':
                    e.f_ref  = src_scene.start

                elif e.f_ref == -1:
                    e.f_ref = src_scene.start + src_scene.count - 1

                elif e.f_ref == 0:
                    e.f_ref = src_scene.start

            if effects.has_effect('title'):
                e: Effect = effects.get_effect('title')
                if effects.has_effect('zoom_in'):
                    e_zoom_in = effects.get_effect('zoom_in')
                    e.f_ref = e_zoom_in.f_ref
                    e.start = e_zoom_in.loop - 1

                else:
                    e.f_ref = 0
                    if e.loop <= 0:
                        e.loop = 1

            if e := effects.get_effect('fadein'):
                e.f_ref = 0


    def frame_count(self, exclude_loop: bool = False) -> int:
        count: int = 0
        for src_scene in self._scenes:
            if src_scene.in_scene is None:
                self._consolidate_scene(src_scene)
            count += src_scene.count

            if (
                src_scene.in_scene is not None
                and 'effects' in src_scene.in_scene
                and src_scene.in_scene['effects'] is not None
            ):
                e: Effect = src_scene.in_scene['effects'].get_effect('se_loop')
                if e is not None:
                    count += sum(e.extra_param)

            if not exclude_loop:
                # Exception: do not count loop when upscaling
                if src_scene.effects is not None:
                    e: Effect = src_scene.effects.get_effect('zoom_in')
                    count += e.loop if e is not None else 0

                    e: Effect = src_scene.effects.get_effect('loop')
                    count += e.loop if e is not None else 0

        return count


    def last_frame_no(self) -> int:
        """Return the last frame no of the scene.
        Do not forget to add 1 to calculate the number of frames
        """
        last_scene = self._scenes[-1]
        return last_scene.start + last_scene.count - 1


    def first_frame_no(self) -> int:
        """Returns the frame no of the 1st source"""
        return self._scenes[0].start


    def primary_scene(self) -> SrcScene:
        primary_scene = self._scenes[0]
        if primary_scene.in_scene is None:
            self._consolidate_scene(primary_scene)
        return primary_scene


    def __len__(self) -> int:
        return len(self._scenes)


    def get_frame_replace(self) -> dict[int, int]:
        frame_replace: dict[int, int] = {}
        for s in self._scenes:
            frame_replace.update(s.in_scene['replace'])
        return frame_replace


    def consolidate(self, task_name: TaskName, watermark: bool) -> None:
        from ..consolidate_src import consolidate_src_scene
        for src_scene in self._scenes:
            if src_scene.in_scene is None:
                self._consolidate_scene(src_scene)

            consolidate_src_scene(
                scene=src_scene.in_scene,
                task_name=task_name,
                watermark=watermark
            )


    def get_src_scene_from_frame_no(self, frame_no: int) -> SrcScene:
        for src_scene in self._scenes:
            start: int = src_scene.in_scene['start']
            end: int = src_scene.in_scene['start'] + src_scene.in_scene['count'] - 1
            if start <= frame_no <= end:
                return src_scene
        raise ValueError(f"Scene not found for frame no. {frame_no}")
        return None


    def get_src_scene_from_frame_index(self, index: int) -> SrcScene:
        """Return src scene"""
        start = 0
        for src_scene in self._scenes:
            end: int = start + src_scene.in_scene['count'] - 1
            if start <= index <= end:
                return src_scene
            start = end + 1
        raise ValueError(f"Scene not found for frame index {index}")
        return None


    def has_effects(self) -> bool:
        for s in self._scenes:
            if s.effects is None:
                return False
            if s.effects.has_effects():
                return True
        return False


    def has_effect(self, name: EffectName) -> bool:
        for s in self._scenes:
            if s.effects is not None and s.effects.has_effect(name):
                return True
        return False


    def get_edition(self) -> str:
        k_eds: set[str] = set()
        for s in self._scenes:
            k_eds.add(s.in_scene['k_ed'])
        if len(k_eds) > 1:
            raise ValueError(f"{':'.join(s['k_ed_ep_ch_no'])} uses mor than 1 edition: {k_eds}")
        return k_eds.pop()


    def __repr__(self):
        class_str = "SrcScenes("
        for s in self.scenes():
            class_str += s.__repr__() + ","
        return class_str + "\n    )"


    def has_dsr(self) -> bool:
        for s in self._scenes:
            if (
                'dsr' in s.in_scene
                and s.in_scene['dsr'] is not None
                and s.in_scene['dsr'].has_patches()
            ):
                return True
        return False


    def dsr_hash(self) -> str:
        hashes: list[str] = []
        for s in self._scenes:
            if 'dsr' in s.in_scene and s.in_scene['dsr'].has_patches():
                hashes.append(f"{s.in_scene['dsr'].hash()}")
        return ";".join(hashes)


    def has_warp(self) -> bool:
        for s in self._scenes:
            if (
                'warp' in s.in_scene
                and s.in_scene['warp'] is not None
                and len(s.in_scene['warp']) > 0
            ):
                return True
        return False


    def warp_hash(self) -> str:
        # hashes: list[str] = []
        hashes: str = ""
        for s in self._scenes:
            if 'warp' in s.in_scene and len(s.in_scene['warp'].keys()) > 0:
                warps: dict[int, Warp] = s.in_scene['warp']
                hashes = ','.join([f"{k}:{v}" for k, v in warps.items()])
        return hashes


