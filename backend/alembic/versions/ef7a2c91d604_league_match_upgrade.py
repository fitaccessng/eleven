"""explicit league membership and persistent match results

Revision ID: ef7a2c91d604
Revises: a3e1c8d5f7b2
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "ef7a2c91d604"
down_revision: Union[str, Sequence[str], None] = "a3e1c8d5f7b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("leagues") as batch:
        batch.add_column(sa.Column("season_starts_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table(
        "league_participants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("league_id", sa.Integer(), sa.ForeignKey("leagues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organisation_id", sa.Integer(), sa.ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False),
        sa.UniqueConstraint("league_id", "organisation_id"),
    )
    op.create_index("ix_league_participants_league_id", "league_participants", ["league_id"])
    op.create_index("ix_league_participants_organisation_id", "league_participants", ["organisation_id"])
    with op.batch_alter_table("match_fixtures") as batch:
        batch.add_column(sa.Column("opponent_organisation_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "fk_match_fixtures_opponent_organisation_id_organisations",
            "organisations",
            ["opponent_organisation_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.add_column(sa.Column("events", sa.JSON(), nullable=True))
        batch.add_column(sa.Column("team_stats", sa.JSON(), nullable=True))
        batch.create_index("ix_match_fixtures_opponent_organisation_id", ["opponent_organisation_id"])
    op.execute(
        sa.text(
            """
            UPDATE match_fixtures
            SET opponent_organisation_id = (
                SELECT organisations.id
                FROM organisations
                JOIN organisations AS home_club ON home_club.id = match_fixtures.organisation_id
                WHERE lower(trim(organisations.name)) = lower(trim(match_fixtures.opponent_name))
                  AND lower(trim(coalesce(organisations.city, ''))) = lower(trim(coalesce(home_club.city, '')))
                  AND lower(trim(coalesce(organisations.country, ''))) = lower(trim(coalesce(home_club.country, '')))
                ORDER BY organisations.id
                LIMIT 1
            )
            WHERE opponent_organisation_id IS NULL
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT INTO league_participants (league_id, organisation_id)
            SELECT league_id, organisation_id
            FROM match_fixtures
            WHERE league_id IS NOT NULL
            GROUP BY league_id, organisation_id
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT INTO league_participants (league_id, organisation_id)
            SELECT league_id, opponent_organisation_id
            FROM match_fixtures
            WHERE league_id IS NOT NULL AND opponent_organisation_id IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1 FROM league_participants
                  WHERE league_participants.league_id = match_fixtures.league_id
                    AND league_participants.organisation_id = match_fixtures.opponent_organisation_id
              )
            GROUP BY league_id, opponent_organisation_id
            """
        )
    )
    op.create_table(
        "match_player_stats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fixture_id", sa.Integer(), sa.ForeignKey("match_fixtures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organisation_id", sa.Integer(), sa.ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("goals", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("assists", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rating", sa.Float(), nullable=False, server_default="6"),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.UniqueConstraint("fixture_id", "player_id", name="uq_match_player_fixture_player"),
    )
    op.create_index("ix_match_player_stats_fixture_id", "match_player_stats", ["fixture_id"])
    op.create_index("ix_match_player_stats_player_id", "match_player_stats", ["player_id"])


def downgrade() -> None:
    op.drop_index("ix_match_player_stats_player_id", table_name="match_player_stats")
    op.drop_index("ix_match_player_stats_fixture_id", table_name="match_player_stats")
    op.drop_table("match_player_stats")
    with op.batch_alter_table("match_fixtures") as batch:
        batch.drop_index("ix_match_fixtures_opponent_organisation_id")
        batch.drop_column("team_stats")
        batch.drop_column("events")
        batch.drop_constraint("fk_match_fixtures_opponent_organisation_id_organisations", type_="foreignkey")
        batch.drop_column("opponent_organisation_id")
    op.drop_index("ix_league_participants_organisation_id", table_name="league_participants")
    op.drop_index("ix_league_participants_league_id", table_name="league_participants")
    op.drop_table("league_participants")
    with op.batch_alter_table("leagues") as batch:
        batch.drop_column("season_starts_at")
