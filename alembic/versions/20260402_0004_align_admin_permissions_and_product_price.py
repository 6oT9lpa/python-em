"""Align default role permissions and make product price optional."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20260402_0004"
down_revision: Union[str, Sequence[str], None] = "20260401_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

USER_ROLE_ID = "1cf81e65-ef64-4b48-b813-67db0f30d497"
MANAGER_ROLE_ID = "4f481b6b-84f6-4f96-a761-b4a8ae2c8fc8"
HELPER_ROLE_ID = "2803c4fe-ec0d-4f7e-b97f-9d460612c4eb"
ADMIN_ROLE_ID = "72e2dc99-f0ef-4e18-b8d8-3ab1e0c3501d"


def upgrade() -> None:
    op.alter_column(
        "products",
        "price_product",
        existing_type=sa.Numeric(10, 2),
        nullable=True,
    )

    permissions_table = sa.table(
        "permissions",
        sa.column("role_id", postgresql.UUID(as_uuid=True)),
        sa.column("create_new_role", sa.Boolean),
        sa.column("update_role", sa.Boolean),
        sa.column("read_permision_the_role", sa.Boolean),
        sa.column("update_permision_the_role", sa.Boolean),
        sa.column("delete_role", sa.Boolean),
        sa.column("delete_user", sa.Boolean),
        sa.column("recovery_user", sa.Boolean),
        sa.column("update_user", sa.Boolean),
        sa.column("check_user", sa.Boolean),
        sa.column("create_new_product", sa.Boolean),
        sa.column("update_product", sa.Boolean),
        sa.column("delete_product", sa.Boolean),
    )

    op.execute(
        permissions_table.update()
        .where(permissions_table.c.role_id == USER_ROLE_ID)
        .values(
            create_new_role=False,
            update_role=False,
            read_permision_the_role=False,
            update_permision_the_role=False,
            delete_role=False,
            delete_user=False,
            recovery_user=False,
            update_user=False,
            check_user=False,
            create_new_product=False,
            update_product=False,
            delete_product=False,
        )
    )
    op.execute(
        permissions_table.update()
        .where(permissions_table.c.role_id == MANAGER_ROLE_ID)
        .values(
            create_new_role=False,
            update_role=False,
            read_permision_the_role=False,
            update_permision_the_role=False,
            delete_role=False,
            delete_user=False,
            recovery_user=False,
            update_user=False,
            check_user=False,
            create_new_product=True,
            update_product=True,
            delete_product=True,
        )
    )
    op.execute(
        permissions_table.update()
        .where(permissions_table.c.role_id == HELPER_ROLE_ID)
        .values(
            create_new_role=False,
            update_role=False,
            read_permision_the_role=False,
            update_permision_the_role=False,
            delete_role=False,
            delete_user=False,
            recovery_user=True,
            update_user=False,
            check_user=True,
            create_new_product=False,
            update_product=False,
            delete_product=False,
        )
    )
    op.execute(
        permissions_table.update()
        .where(permissions_table.c.role_id == ADMIN_ROLE_ID)
        .values(
            create_new_role=True,
            update_role=True,
            read_permision_the_role=True,
            update_permision_the_role=True,
            delete_role=True,
            delete_user=True,
            recovery_user=True,
            update_user=True,
            check_user=True,
            create_new_product=True,
            update_product=True,
            delete_product=True,
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE products
            SET price_product = 0.01
            WHERE price_product IS NULL
            """
        )
    )
    op.alter_column(
        "products",
        "price_product",
        existing_type=sa.Numeric(10, 2),
        nullable=False,
    )

    permissions_table = sa.table(
        "permissions",
        sa.column("role_id", postgresql.UUID(as_uuid=True)),
        sa.column("create_new_role", sa.Boolean),
        sa.column("update_role", sa.Boolean),
        sa.column("read_permision_the_role", sa.Boolean),
        sa.column("update_permision_the_role", sa.Boolean),
        sa.column("delete_role", sa.Boolean),
        sa.column("delete_user", sa.Boolean),
        sa.column("recovery_user", sa.Boolean),
        sa.column("update_user", sa.Boolean),
        sa.column("check_user", sa.Boolean),
        sa.column("create_new_product", sa.Boolean),
        sa.column("update_product", sa.Boolean),
        sa.column("delete_product", sa.Boolean),
    )

    op.execute(
        permissions_table.update()
        .where(permissions_table.c.role_id == HELPER_ROLE_ID)
        .values(
            create_new_role=False,
            update_role=False,
            read_permision_the_role=True,
            update_permision_the_role=False,
            delete_role=False,
            delete_user=False,
            recovery_user=True,
            update_user=True,
            check_user=True,
            create_new_product=True,
            update_product=True,
            delete_product=True,
        )
    )
