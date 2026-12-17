from dataclasses import dataclass, field


@dataclass
class CareerRecord:
    appearances: int = 0
    goals: int = 0
    assists: int = 0
    awards: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)
    clubs: list[str] = field(default_factory=list)


class CareerEngine:
    def record_match(self, career: CareerRecord, goals: int = 0, assists: int = 0,
                     club: str | None = None) -> CareerRecord:
        career.appearances += 1
        career.goals += goals
        career.assists += assists
        if club and club not in career.clubs:
            career.clubs.append(club)
        return career

    def add_milestone(self, career: CareerRecord, milestone: str) -> CareerRecord:
        if milestone not in career.achievements:
            career.achievements.append(milestone)
        return career
