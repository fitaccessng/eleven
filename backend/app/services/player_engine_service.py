import json
from dataclasses import asdict
from random import Random

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.engines.player_engine.development import (
    DevelopmentConfig,
    DevelopmentEngine,
    age_development_factor,
)
from app.engines.player_engine.training import TrainingEngine, TrainingProgramme
from app.engines.player_engine.fitness import FitnessEngine, FitnessState
from app.engines.player_engine.injuries import InjuryEngine
from app.engines.player_engine.recovery import RecoveryEngine, RecoveryState
from app.engines.player_engine.morale import MoraleEngine, MoraleState
from app.engines.player_engine.form import FormEngine, FormState
from app.engines.player_engine.performance import MatchContext
from app.engines.player_engine.performance_calculator import PerformanceCalculator
from app.engines.player_engine.valuation import calculate_market_value, development_trajectory
from app.engines.player_engine.career import CareerEngine, CareerRecord
from app.engines.player_engine.retirement import retirement_decision
from app.engines.player_engine.fatigue import fatigue_performance_multiplier
from app.engines.player_engine.match_engine_integration import MatchEnginePlayerIntegration
from app.engines.player_engine.match_rating import calculate_match_rating
from app.engines.player_engine.personality_effects import Personality, personality_modifier
from app.engines.player_engine.player_images import player_portrait_url
from app.engines.player_engine.player_lifecycle import is_peak_age, should_consider_retirement
from app.engines.player_engine.player_validation import validate_generated_player
from app.engines.player_engine.positions import PositionGenerator
from app.engines.player_engine.progression import ProgressionEngine, ProgressionSnapshot
from app.engines.player_engine.training import TrainingEngine, TrainingProgramme
from app.engines.player_engine.market_value import market_value_for_public_response
from app.models import (
    Player, PlayerCareer, PlayerDevelopment, PlayerHistory, PlayerValuation,
)


class PlayerEngineService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def _player(self, player_id: int) -> Player | None:
        result = await self.db.execute(
            select(Player).options(
                selectinload(Player.attributes), selectinload(Player.potential),
                selectinload(Player.positions), selectinload(Player.styles),
                selectinload(Player.development),
                selectinload(Player.history), selectinload(Player.career),
                selectinload(Player.valuations),
            ).where(Player.id == player_id)
        )
        return result.scalar_one_or_none()

    async def engine_report(
        self,
        player_id: int,
        *,
        refresh: bool = False,
        commit: bool = True,
    ) -> dict | None:
        player = await self._player(player_id)
        if player is None:
            return None

        saved_report = await self.db.scalar(
            select(PlayerHistory)
            .where(
                PlayerHistory.player_id == player_id,
                PlayerHistory.category == "engine_report",
            )
            .order_by(PlayerHistory.id.desc())
            .limit(1)
        )
        if saved_report is not None and not refresh:
            saved = json.loads(saved_report.payload)
            engines = saved.get("engines")
            if isinstance(engines, dict):
                allowed = {
                    "ability", "attributes", "career", "development", "fatigue",
                    "fitness", "form", "injuries", "match_engine_integration",
                    "match_rating", "morale", "performance", "performance_calculator",
                    "personality_effects", "player_lifecycle", "player_validation",
                    "potential", "positions", "progression", "recovery", "retirement",
                    "training", "valuation",
                }
                engines = {name: value for name, value in engines.items() if name in allowed}
            saved["engines"] = engines or {}
            return saved

        if player.attributes is None or player.potential is None:
            raise ValueError(f"Player {player_id} is missing generated attributes or potential")

        attributes = {
            key: getattr(player.attributes, key)
            for key in (
                "passing", "shooting", "dribbling", "defending", "physicality", "pace",
                "stamina", "strength", "vision", "composure", "first_touch", "heading",
                "goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes",
            )
        }
        primary = next(
            (position.position for position in player.positions if position.is_primary),
            "CM",
        )
        position_records = [
            {
                "position": position.position,
                "familiarity": position.familiarity,
                "is_primary": position.is_primary,
            }
            for position in player.positions
        ]
        style_records = [
            {"style": style.style, "suitability": style.suitability}
            for style in player.styles
        ]
        state = await self._ensure_state(player)
        seed = player.id
        match_context = MatchContext(
            minutes=90,
            tactical_bonus=0,
            opponent_strength=50,
            team_chemistry=50,
            match_conditions=50,
        )
        match_result = PerformanceCalculator().calculate(
            attributes,
            primary,
            state.fitness,
            state.morale,
            state.form,
            match_context,
            seed=seed,
        )
        match_score = (
            sum(attributes[name] for name in (
                "passing", "shooting", "dribbling", "first_touch", "vision",
            )) / 5 * 0.42
            + sum(attributes[name] for name in (
                "physicality", "pace", "stamina", "strength",
            )) / 4 * 0.28
            + sum(attributes[name] for name in (
                "composure", "vision", "first_touch",
            )) / 3 * 0.30
        )
        calculated_rating = calculate_match_rating(
            match_score,
            state.fitness / 100,
            state.morale,
            state.form,
            match_context.tactical_bonus,
            match_context.opponent_strength,
            match_context.team_chemistry,
            match_context.match_conditions,
        )
        integration_result = MatchEnginePlayerIntegration().calculate_lineup_performance(
            [{
                "player_id": player.id,
                "attributes": attributes,
                "position": primary,
                "fitness": state.fitness,
                "morale": state.morale,
                "form": state.form,
                "minutes": match_context.minutes,
            }],
            match_context,
            seed=seed,
        )[0]
        estimated_potential = player.potential.estimated_potential
        market_value = market_value_for_public_response(
            current_ability=player.current_ability,
            estimated_potential=estimated_potential,
            age=player.age,
            position=primary,
            reputation=player.reputation,
            recent_form=state.form,
            contract_years=player.contract_years,
        )
        next_attributes, development_changes = DevelopmentEngine(
            Random(seed)
        ).progress_attributes(
            attributes,
            player.potential.true_potential,
            player.current_ability,
            player.age,
            DevelopmentConfig(
                coaching_quality=50,
                facility_quality=50,
                playing_time=50,
                professionalism=state.professionalism,
                determination=state.determination,
                programme_intensity=50,
            ),
        )
        trained_attributes = TrainingEngine().apply(
            attributes,
            TrainingProgramme(
                name="Baseline balanced programme",
                focus="balanced",
                intensity=50,
            ),
            Random(seed),
        )
        progression = ProgressionEngine().age_player(
            ProgressionSnapshot(
                age=player.age,
                current_ability=player.current_ability,
                attributes=attributes,
                estimated_potential=estimated_potential,
            ),
            Random(seed),
        )
        injury_forecast = InjuryEngine().evaluate(
            state.fitness,
            state.fatigue,
            match_context.minutes,
            random_seed=seed,
        )
        recovery_state = RecoveryEngine().advance(
            RecoveryState(state.injury_days_remaining, state.injury_severity),
            days=0,
        )
        morale_after_baseline_match = MoraleEngine().apply_team_chemistry(
            MoraleState(state.morale, state.confidence),
            match_context.team_chemistry,
        )
        morale_after_baseline_match = MoraleEngine().update_playing_time(
            morale_after_baseline_match,
            match_context.minutes,
        )
        form_after_baseline_match = FormEngine().add_rating(
            FormState(state.form),
            match_result.match_rating,
        )
        career = player.career
        career_record = CareerRecord(
            appearances=career.appearances if career else 0,
            goals=career.goals if career else 0,
            assists=career.assists if career else 0,
            awards=json.loads(career.awards) if career else [],
            achievements=json.loads(career.achievements) if career else [],
            clubs=json.loads(career.clubs) if career else [],
        )
        projected_career = CareerEngine().record_match(
            CareerRecord(
                appearances=career_record.appearances,
                goals=career_record.goals,
                assists=career_record.assists,
                awards=list(career_record.awards),
                achievements=list(career_record.achievements),
                clubs=list(career_record.clubs),
            ),
            goals=match_result.goals,
            assists=match_result.assists,
        )
        portrait_url = player_portrait_url(player.id)
        generated_player = {
            "age": player.age,
            "current_ability": player.current_ability,
            "true_potential": player.potential.true_potential,
            "position_records": [
                {
                    "position": position["position"],
                    "is_primary": position["is_primary"],
                }
                for position in position_records
            ],
            "attribute_records": attributes,
        }
        validate_generated_player(generated_player)

        report = {
            "assumptions": {
                "note": (
                    "Match, injury, training, development, and next-season values are "
                    "deterministic baseline projections. They do not update player state "
                    "or count as real career events."
                ),
                "match_minutes": match_context.minutes,
                "opponent_strength": match_context.opponent_strength,
                "team_chemistry": match_context.team_chemistry,
                "match_conditions": match_context.match_conditions,
            },
            "engines": {
                "ability": {"current_ability": player.current_ability},
                "attributes": attributes,
                "career": {
                    "recorded": asdict(career_record),
                    "after_baseline_match_projection": asdict(projected_career),
                },
                "development": {
                    "age_factor": age_development_factor(player.age),
                    "projected_attribute_changes": development_changes,
                    "projected_attributes": next_attributes,
                },
                "fatigue": {
                    "current_fatigue": state.fatigue,
                    "performance_multiplier": fatigue_performance_multiplier(state.fatigue),
                },
                "fitness": {
                    "current_fitness": state.fitness,
                    "current_fatigue": state.fatigue,
                    "performance_multiplier": FitnessEngine().performance_multiplier(
                        FitnessState(state.fitness, state.fatigue)
                    ),
                    "after_baseline_match_projection": asdict(
                        FitnessEngine().apply_match(
                            FitnessState(state.fitness, state.fatigue),
                            match_context.minutes,
                        )
                    ),
                },
                "form": {
                    "current_form": state.form,
                    "performance_multiplier": FormEngine().performance_multiplier(
                        FormState(state.form)
                    ),
                    "after_baseline_match_projection": {
                        "form": form_after_baseline_match.form,
                    },
                },
                "injuries": {
                    "current_days_remaining": state.injury_days_remaining,
                    "current_severity": state.injury_severity,
                    "baseline_load_forecast": asdict(injury_forecast),
                },
                "match_engine_integration": integration_result,
                "match_rating": {"baseline_rating": calculated_rating},
                "morale": {
                    "current_morale": state.morale,
                    "current_confidence": state.confidence,
                    "after_baseline_match_projection": {
                        "morale": morale_after_baseline_match.morale,
                        "confidence": morale_after_baseline_match.confidence,
                    },
                },
                "performance": asdict(match_result),
                "performance_calculator": asdict(match_result),
                "personality_effects": {
                    "professionalism": state.professionalism,
                    "determination": state.determination,
                    "modifier": personality_modifier(
                        Personality(state.professionalism, state.determination)
                    ),
                },
                "player_lifecycle": {
                    "is_peak_age": is_peak_age(player.age),
                    "should_consider_retirement": should_consider_retirement(
                        player.age,
                        player.current_ability,
                    ),
                },
                "player_validation": {"valid": True},
                "potential": {
                    "estimated_potential": estimated_potential,
                    "development_curve": player.potential.development_curve,
                },
                "positions": position_records,
                "progression": progression,
                "recovery": {
                    **asdict(recovery_state),
                    "return_to_training": RecoveryEngine().return_to_training(recovery_state),
                    "return_to_match": RecoveryEngine().return_to_match(recovery_state),
                },
                "retirement": {
                    "would_retire_now": retirement_decision(
                        player.age,
                        player.current_ability,
                        state.injury_days_remaining,
                    ),
                },
                "valuation": {
                    "market_value_usd": market_value,
                    "development_trajectory": development_trajectory(
                        player.current_ability,
                        estimated_potential,
                        player.age,
                    ),
                },
                "training": {
                    "programme": "Baseline balanced programme",
                    "projected_attribute_changes": {
                        name: value - attributes[name]
                        for name, value in trained_attributes.items()
                        if value != attributes[name]
                    },
                },
            },
        }
        if refresh:
            await self.db.execute(
                delete(PlayerHistory).where(
                    PlayerHistory.player_id == player_id,
                    PlayerHistory.category == "engine_report",
                )
            )
        self.db.add(PlayerHistory(
            player_id=player.id,
            category="engine_report",
            payload=json.dumps(report),
        ))
        player.portrait_url = portrait_url
        if commit:
            await self.db.commit()
        else:
            await self.db.flush()
        return report

    async def saved_engine_runs(self, player_id: int, limit: int = 50) -> list[dict]:
        result = await self.db.execute(
            select(PlayerHistory)
            .where(
                PlayerHistory.player_id == player_id,
                PlayerHistory.category == "engine_run",
            )
            .order_by(PlayerHistory.id.desc())
            .limit(limit)
        )
        return [json.loads(run.payload) for run in result.scalars().all()]

    async def ensure_can_access(self, player: Player, identity: dict) -> bool:
        organisation_id = identity.get("organisation_id")
        if organisation_id is None:
            return True
        return player.organisation_id in (None, organisation_id)

    async def _ensure_state(self, player: Player) -> PlayerDevelopment:
        if player.development is not None:
            return player.development

        state = await self.db.scalar(
            select(PlayerDevelopment).where(PlayerDevelopment.player_id == player.id)
        )
        if state is None:
            state = PlayerDevelopment(player_id=player.id)
            self.db.add(state)
            await self.db.flush()

        player.development = state
        return state

    async def _ensure_career(self, player: Player) -> PlayerCareer:
        if player.career is not None:
            return player.career

        career = await self.db.scalar(
            select(PlayerCareer).where(PlayerCareer.player_id == player.id)
        )
        if career is None:
            career = PlayerCareer(player_id=player.id)
            self.db.add(career)
            await self.db.flush()

        player.career = career
        return career

    async def train(self, player_id: int, request) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        state = await self._ensure_state(player)
        attrs = {key: getattr(player.attributes, key) for key in (
            "passing", "shooting", "dribbling", "defending", "physicality", "pace",
            "stamina", "strength", "vision", "composure", "first_touch", "heading",
            "goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes",
        )}
        updated = TrainingEngine().apply(attrs, TrainingProgramme(
            request.name, request.focus, request.intensity,
            request.coaching_quality, request.facility_quality,
        ))
        for key, value in updated.items():
            setattr(player.attributes, key, value)
        fitness = FitnessEngine().apply_training(FitnessState(state.fitness, state.fatigue), request.intensity)
        state.fitness, state.fatigue = fitness.fitness, fitness.fatigue
        state.return_to_match = state.injury_days_remaining == 0 and state.fitness >= 35
        state.return_to_training = state.injury_days_remaining <= 7 and state.fatigue < 95
        self.db.add(PlayerHistory(player_id=player_id, category="training", payload=json.dumps({
            "name": request.name, "focus": request.focus, "intensity": request.intensity,
        })))
        await self.db.commit()
        await self.db.refresh(player)
        return await self.development(player_id)

    async def develop(self, player_id: int, request) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        state = await self._ensure_state(player)
        attrs = {key: getattr(player.attributes, key) for key in (
            "passing", "shooting", "dribbling", "defending", "physicality", "pace",
            "stamina", "strength", "vision", "composure", "first_touch", "heading",
            "goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes",
        )}
        config = DevelopmentConfig(
            coaching_quality=request.coaching_quality,
            facility_quality=request.facility_quality,
            playing_time=request.playing_time,
            professionalism=state.professionalism,
            determination=state.determination,
            programme_intensity=request.programme_intensity,
        )
        updated, changes = DevelopmentEngine().progress_attributes(
            attrs, player.potential.true_potential, player.current_ability,
            player.age, config,
        )
        for key, value in updated.items():
            setattr(player.attributes, key, value)
        if changes:
            player.current_ability = min(player.potential.true_potential, max(
                player.current_ability,
                int(round(sum(updated[key] for key in ("passing", "shooting", "dribbling", "defending", "physicality")) / 5)),
            ))
        self.db.add(PlayerHistory(player_id=player_id, category="development", payload=json.dumps(changes)))
        await self.db.commit()
        await self.db.refresh(player)
        return await self.development(player_id)

    async def development(self, player_id: int) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        state = await self._ensure_state(player)
        await self.db.commit()
        return {key: getattr(state, key) for key in (
            "fitness", "fatigue", "morale", "confidence", "form",
            "professionalism", "determination", "injury_days_remaining",
            "injury_severity", "return_to_training", "return_to_match",
        )}

    async def evaluate_injury(self, player_id: int, minutes_load: int, seed: int | None = None) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        state = await self._ensure_state(player)
        result = InjuryEngine().evaluate(state.fitness, state.fatigue, minutes_load, seed)
        if result.injured:
            state.injury_days_remaining = result.duration_days
            state.injury_severity = result.severity
            state.return_to_training = False
            state.return_to_match = False
        await self.db.commit()
        return await self.development(player_id)

    async def recover(self, player_id: int, days: int = 1, medical_quality: int = 50) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        state = await self._ensure_state(player)
        fitness = FitnessEngine().recover(FitnessState(state.fitness, state.fatigue), medical_quality, days)
        state.fitness, state.fatigue = fitness.fitness, fitness.fatigue
        recovery = RecoveryEngine().advance(RecoveryState(state.injury_days_remaining, state.injury_severity), days, medical_quality)
        state.injury_days_remaining = recovery.injury_days_remaining
        state.injury_severity = recovery.severity
        state.return_to_training = recovery.return_to_training(recovery)
        state.return_to_match = recovery.return_to_match(recovery)
        await self.db.commit()
        return await self.development(player_id)

    async def record_performance(self, player_id: int, request) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        state = await self._ensure_state(player)
        primary = next((p.position for p in player.positions if p.is_primary), "CM")
        attrs = {key: getattr(player.attributes, key) for key in (
            "passing", "shooting", "dribbling", "defending", "physicality", "pace",
            "stamina", "strength", "vision", "composure", "first_touch", "heading",
            "goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes",
        )}
        result = PerformanceCalculator().calculate(
            attrs, primary, state.fitness, state.morale, state.form,
            MatchContext(request.minutes, request.tactical_bonus, request.opponent_strength,
                          request.team_chemistry, request.match_conditions), request.seed,
        )
        fitness = FitnessEngine().apply_match(FitnessState(state.fitness, state.fatigue), request.minutes)
        state.fitness, state.fatigue = fitness.fitness, fitness.fatigue
        state.return_to_match = state.injury_days_remaining == 0 and state.fitness >= 35
        form = FormEngine().add_rating(FormState(state.form), result.match_rating)
        state.form = form.form
        morale = MoraleEngine().apply_team_chemistry(MoraleState(state.morale), request.team_chemistry)
        morale = MoraleEngine().update_playing_time(morale, request.minutes)
        state.morale = morale.morale
        payload = {key: getattr(result, key) for key in (
            "match_rating", "goals", "assists", "pass_accuracy", "tackles",
            "interceptions", "saves", "chances_created", "distance_covered_km",
        )}
        self.db.add(PlayerHistory(player_id=player_id, category="performance", payload=json.dumps(payload)))
        career = await self._ensure_career(player)
        career.appearances += 1
        career.goals += result.goals
        career.assists += result.assists
        await self.db.commit()
        return payload

    async def valuation(self, player_id: int) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        primary = next((p.position for p in player.positions if p.is_primary), "CM")
        state = await self._ensure_state(player)
        estimated = player.potential.estimated_potential if player.potential else player.current_ability
        value = calculate_market_value(
            player.current_ability, estimated, player.age, primary,
            reputation=player.reputation,
            recent_form=state.form,
            contract_years=player.contract_years,
        )
        self.db.add(PlayerValuation(player_id=player_id, market_value=value))
        await self.db.commit()
        return {
            "market_value": value,
            "estimated_potential": estimated,
            "development_trajectory": development_trajectory(player.current_ability, estimated, player.age),
        }

    async def career(self, player_id: int) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        career = await self._ensure_career(player)
        await self.db.commit()
        return {
            "appearances": career.appearances,
            "goals": career.goals,
            "assists": career.assists,
            "awards": json.loads(career.awards),
            "achievements": json.loads(career.achievements),
            "clubs": json.loads(career.clubs),
            "retired": career.retired,
        }

    async def retire(self, player_id: int) -> dict:
        player = await self._player(player_id)
        if player is None:
            return None
        state = await self._ensure_state(player)
        career = await self._ensure_career(player)
        career.retired = retirement_decision(player.age, player.current_ability, state.injury_days_remaining)
        await self.db.commit()
        return await self.career(player_id)
