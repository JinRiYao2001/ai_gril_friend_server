"""add_summary_to_friendships

Revision ID: b3c7d9e1f4a2
Revises: a20af2d1c34a
Create Date: 2026-04-12 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b3c7d9e1f4a2'
down_revision: Union[str, None] = 'a20af2d1c34a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'friendships',
        sa.Column('history_summary', sa.Text(), nullable=True),
    )
    op.add_column(
        'friendships',
        sa.Column(
            'summary_covers_through_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column('friendships', 'summary_covers_through_at')
    op.drop_column('friendships', 'history_summary')
