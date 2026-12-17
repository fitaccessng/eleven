from random import Random


class AttributeGenerator:
    def __init__(self, rng: Random):
        self.rng = rng

    def generate(self, ability: int, potential: int, age: int, primary_position: str) -> dict:
        spread = max(ability - 18, 20)
        attrs = {
            "passing": self._value(ability), "shooting": self._value(ability),
            "dribbling": self._value(ability), "defending": self._value(ability),
            "physicality": self._value(ability), "pace": self._value(ability),
            "stamina": self._value(ability), "strength": self._value(ability),
            "vision": self._value(ability), "composure": self._value(ability),
            "first_touch": self._value(ability), "heading": self._value(ability),
            "goalkeeping": self._value(25 if primary_position != "GK" else 70),
            "goalkeeping_handling": self._value(25 if primary_position != "GK" else 68),
            "goalkeeping_reflexes": self._value(25 if primary_position != "GK" else 72),
        }
        # Specialise key outfield and goalkeeper attributes.
        if primary_position == "GK":
            attrs["goalkeeping"] = max(attrs["goalkeeping"], 65)
            attrs["goalkeeping_handling"] = max(attrs["goalkeeping_handling"], 65)
            attrs["goalkeeping_reflexes"] = max(attrs["goalkeeping_reflexes"], 65)
        return attrs

    def _value(self, base: int) -> int:
        value = int(self.rng.gauss(base, 8))
        return max(1, min(99, value))
