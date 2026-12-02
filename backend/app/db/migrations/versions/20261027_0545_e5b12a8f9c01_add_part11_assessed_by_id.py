"""add_part11_assessed_by_id

Revision ID: e5b12a8f9c01
Revises: dcafc6de25d8
Create Date: 2026-10-27 05:45:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e5b12a8f9c01'
down_revision: Union[str, None] = 'dcafc6de25d8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Forward-only migration adding assessed_by_id to enforce Four-Eyes principle on Part 11 assessments
    op.add_column('part11_assessments', sa.Column('assessed_by_id', sa.UUID(), nullable=True))
    try:
        op.create_foreign_key(
            'fk_part11_assessments_assessed_by_id_users',
            'part11_assessments',
            'users',
            ['assessed_by_id'],
            ['id'],
        )
    except NotImplementedError:
        # SQLite does not support ALTER TABLE ADD CONSTRAINT FOREIGN KEY in offline mode
        pass


def downgrade() -> None:
    try:
        op.drop_constraint('fk_part11_assessments_assessed_by_id_users', 'part11_assessments', type_='foreignkey')
    except NotImplementedError:
        pass
    op.drop_column('part11_assessments', 'assessed_by_id')
