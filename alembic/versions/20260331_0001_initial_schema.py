"""Initial users, roles, permissions and products schema."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20260331_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

USER_ROLE_ID = "1cf81e65-ef64-4b48-b813-67db0f30d497"
MANAGER_ROLE_ID = "4f481b6b-84f6-4f96-a761-b4a8ae2c8fc8"
HELPER_ROLE_ID = "2803c4fe-ec0d-4f7e-b97f-9d460612c4eb"
ADMIN_ROLE_ID = "72e2dc99-f0ef-4e18-b8d8-3ab1e0c3501d"
PRODUCT_ALPHA_ID = "7f67c662-5101-4dc0-9f11-7780c3118410"
PRODUCT_BETA_ID = "2756f89e-84c2-4d0c-9d9c-282b3b394afb"
PRODUCT_GAMMA_ID = "5688bdf6-7540-48c7-8d68-f9295fb38d58"


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("role_name", sa.String(length=100), nullable=False),
        sa.Column("create_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("update_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("role_id"),
        sa.UniqueConstraint("role_name"),
    )

    op.create_table(
        "products",
        sa.Column("product_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name_product", sa.String(length=255), nullable=False),
        sa.Column("desc_product", sa.Text(), nullable=False),
        sa.Column("url_img_product", sa.String(length=2048), nullable=True),
        sa.Column("price_product", sa.Numeric(10, 2), nullable=False),
        sa.Column("create_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("update_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("product_id"),
    )
    op.create_index(op.f("ix_products_name_product"), "products", ["name_product"], unique=False)

    op.create_table(
        "permissions",
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("create_new_role", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("update_role", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("read_permision_the_role", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("update_permision_the_role", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("delete_role", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("delete_user", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("recovery_user", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("update_user", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("check_user", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("create_new_product", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("update_product", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("delete_product", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.role_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("role_id"),
    )

    op.create_table(
        "users",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_login", sa.String(length=50), nullable=False),
        sa.Column("user_f_name", sa.String(length=100), nullable=False),
        sa.Column("user_s_name", sa.String(length=100), nullable=False),
        sa.Column("user_m_name", sa.String(length=100), nullable=True),
        sa.Column("user_email", sa.String(length=255), nullable=False),
        sa.Column("user_password", sa.String(length=64), nullable=False),
        sa.Column("user_is_active", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("user_email_confirmed", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("create_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("update_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.role_id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("user_id"),
        sa.UniqueConstraint("user_email"),
        sa.UniqueConstraint("user_login"),
    )
    op.create_index(op.f("ix_users_role_id"), "users", ["role_id"], unique=False)

    roles_table = sa.table(
        "roles",
        sa.column("role_id", postgresql.UUID(as_uuid=True)),
        sa.column("role_name", sa.String),
    )
    products_table = sa.table(
        "products",
        sa.column("product_id", postgresql.UUID(as_uuid=True)),
        sa.column("name_product", sa.String),
        sa.column("desc_product", sa.Text),
        sa.column("url_img_product", sa.String),
        sa.column("price_product", sa.Numeric),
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

    op.bulk_insert(
        roles_table,
        [
            {"role_id": USER_ROLE_ID, "role_name": "Пользователь"},
            {"role_id": MANAGER_ROLE_ID, "role_name": "Менеджер"},
            {"role_id": HELPER_ROLE_ID, "role_name": "Хелпер"},
            {"role_id": ADMIN_ROLE_ID, "role_name": "Админ"},
        ],
    )
    op.bulk_insert(
        permissions_table,
        [
            {
                "role_id": USER_ROLE_ID,
                "create_new_role": False,
                "update_role": False,
                "read_permision_the_role": False,
                "update_permision_the_role": False,
                "delete_role": False,
                "delete_user": False,
                "recovery_user": False,
                "update_user": False,
                "check_user": False,
                "create_new_product": False,
                "update_product": False,
                "delete_product": False,
            },
            {
                "role_id": MANAGER_ROLE_ID,
                "create_new_role": False,
                "update_role": False,
                "read_permision_the_role": False,
                "update_permision_the_role": False,
                "delete_role": False,
                "delete_user": False,
                "recovery_user": False,
                "update_user": False,
                "check_user": False,
                "create_new_product": True,
                "update_product": True,
                "delete_product": True,
            },
            {
                "role_id": HELPER_ROLE_ID,
                "create_new_role": False,
                "update_role": False,
                "read_permision_the_role": True,
                "update_permision_the_role": False,
                "delete_role": False,
                "delete_user": False,
                "recovery_user": True,
                "update_user": True,
                "check_user": True,
                "create_new_product": True,
                "update_product": True,
                "delete_product": True,
            },
            {
                "role_id": ADMIN_ROLE_ID,
                "create_new_role": True,
                "update_role": True,
                "read_permision_the_role": True,
                "update_permision_the_role": True,
                "delete_role": True,
                "delete_user": True,
                "recovery_user": True,
                "update_user": True,
                "check_user": True,
                "create_new_product": True,
                "update_product": True,
                "delete_product": True,
            },
        ],
    )
    op.bulk_insert(
        products_table,
        [
            {
                "product_id": PRODUCT_ALPHA_ID,
                "name_product": "Starter Product Alpha",
                "desc_product": "Template product for the storefront grid and cart placeholder.",
                "url_img_product": "/assets/products/template-display.svg",
                "price_product": 1990.00,
            },
            {
                "product_id": PRODUCT_BETA_ID,
                "name_product": "Starter Product Beta",
                "desc_product": "Second demo item loaded directly from PostgreSQL through FastAPI.",
                "url_img_product": "/assets/products/template-display.svg",
                "price_product": 2490.00,
            },
            {
                "product_id": PRODUCT_GAMMA_ID,
                "name_product": "Starter Product Gamma",
                "desc_product": "Use this card as a basis for future product management scenarios.",
                "url_img_product": "/assets/products/template-display.svg",
                "price_product": 3290.00,
            },
        ],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_users_role_id"), table_name="users")
    op.drop_table("users")
    op.drop_table("permissions")
    op.drop_index(op.f("ix_products_name_product"), table_name="products")
    op.drop_table("products")
    op.drop_table("roles")
