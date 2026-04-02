"""Activate newly registered accounts immediately by default."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260331_0002"
down_revision: Union[str, Sequence[str], None] = "20260331_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("users", "user_is_active", server_default=sa.true())
    op.alter_column("users", "user_email_confirmed", server_default=sa.true())

    op.execute(
        sa.text(
            """
            UPDATE users
            SET user_is_active = TRUE,
                user_email_confirmed = TRUE
            WHERE user_is_active = FALSE
              AND user_email_confirmed = FALSE
            """
        )
    )


def downgrade() -> None:
    op.alter_column("users", "user_email_confirmed", server_default=sa.false())
    op.alter_column("users", "user_is_active", server_default=sa.false())

    op.execute(
        sa.text(
            """
            UPDATE users
            SET user_is_active = FALSE,
                user_email_confirmed = FALSE
            WHERE user_is_active = TRUE
              AND user_email_confirmed = TRUE
            """
        )
    )
