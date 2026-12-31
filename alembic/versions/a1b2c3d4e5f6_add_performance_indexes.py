"""add performance indexes

Revision ID: a1b2c3d4e5f6
Revises: 0f06ba9c5bce
Create Date: 2026-12-31 20:05:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "0f06ba9c5bce"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_movies_user_id_created_at_id",
        "movies",
        ["user_id", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_movies_user_id_genre",
        "movies",
        ["user_id", "genre"],
        unique=False,
    )
    op.create_index(
        "ix_movies_user_id_watched",
        "movies",
        ["user_id", "watched"],
        unique=False,
    )
    op.create_index(
        "ix_votes_movie_id",
        "votes",
        ["movie_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_votes_movie_id", table_name="votes")
    op.drop_index("ix_movies_user_id_watched", table_name="movies")
    op.drop_index("ix_movies_user_id_genre", table_name="movies")
    op.drop_index("ix_movies_user_id_created_at_id", table_name="movies")
