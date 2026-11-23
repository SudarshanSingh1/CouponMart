"""Init

Revision ID: c3f61bea163e
Revises: 5982606036c8
Create Date: 2026-10-07 10:09:05.859220

"""

from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = "c3f61bea163e"
down_revision: Union[str, Sequence[str], None] = "5982606036c8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
