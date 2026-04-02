"""Drop obsolete user_email_confirmed column from users."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260401_0003"
down_revision: Union[str, Sequence[str], None] = "20260331_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("users", "user_email_confirmed")


def downgrade() -> None:
    op.add_column(
        "users",
        sa.Column("user_email_confirmed", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
