from pydantic import BaseModel


class PlayerScoutingResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    age: int
    nationality: str
    current_ability: int
    estimated_potential: int
    scouting_confidence: str

    model_config = {'from_attributes': True}

    @classmethod
    def from_player(cls, player):
        estimate = player.potential.estimated_potential if player.potential else player.current_ability
        spread = abs(player.potential.true_potential - estimate) if player.potential else 0
        confidence = 'High' if spread <= 5 else ('Medium' if spread <= 12 else 'Low')
        return cls(
            id=player.id,
            first_name=player.first_name,
            last_name=player.last_name,
            age=player.age,
            nationality=player.nationality,
            current_ability=player.current_ability,
            estimated_potential=estimate,
            scouting_confidence=confidence,
        )
