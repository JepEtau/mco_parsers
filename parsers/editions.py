from dataclasses import dataclass, field
from .types.episode import ep_key



@dataclass
class Edition:
    a_files: dict[str, str]
    v_files: dict[str, str]

    def get_audio_file(self, ep: int | str) -> str:
        return self.a_files[ep_key(ep)]

    def get_video_file(self, ep: int | str) -> str:
        return self.a_files[ep_key(ep)]

    def set_audio_file(self, ep: int | str) -> str:
        return self.a_files[ep_key(ep)]

    def set_video_file(self, ep: int | str) -> str:
        return self.a_files[ep_key(ep)]



@dataclass
class Editions:
    editions: dict[str, Edition] = field(default_factory=dict)

    def available(self) -> list[str]:
        return self.editions.keys()

    def register_audio_file(self, edition: str, filepath: str) -> None:
        """Set the input audio file"""
        self.editions[edition].set_audio_file

