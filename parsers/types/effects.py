from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any
from parsers.hash import calc_hash
from .effect import Effect, EffectName



@dataclass
class Effects(list):
    effects: list[Effect] = field(default_factory=list)

    def do_watermark(self) -> bool:
        for e in self.effects:
            if e.name == 'watermark':
                return True
        return False


    def primary_effect(self) -> Effect | None:
        for e in self.effects:
            if e.name != 'watermark':
                return e
        return None


    def has_effects(self) -> bool:
        for effect in self.effects:
            if effect.fade != 0 or effect.loop != 0:
                return True
        return False


    def has_effect(self, name: EffectName) -> bool:
        if self.effects is None or len(self.effects) == 0:
            return False

        for e in self.effects:
            if e.name == name:
                return True
        return False


    def append(self, object: Any) -> None:
        return self.effects.append(object)


    def get_effect(self, name: EffectName) -> Effect | None:
        """Returns the first effect found
        """
        for e in self.effects:
            if e.name == name:
                return e
        return None


    def get_effects(self, name: EffectName):
        """yield every effect
        """
        for e in self.effects:
            if e.name == name:
                yield e


    def hash(self) -> str:
        if len(self.effects) == 0:
            return ''
        return calc_hash(';'.join(e.hash() for e in self.effects))


    def remove_effect(self, name: EffectName) -> None:
        """Returns the first effect found
        """
        for i, e in enumerate(self.effects):
            if e.name == name:
                del self.effects[i]
                break
