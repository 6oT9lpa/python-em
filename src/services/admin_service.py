from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from uuid import UUID

from fastapi import Depends, HTTPException, UploadFile, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, selectinload

from src.config import get_settings
from src.constants import DEFAULT_USER_ROLE_ID
from src.database import get_session
from src.models.permission import Permission
from src.models.product import Product
from src.models.role import Role
from src.models.user import User
from src.schemas.admin import (
    AdminAccessResponse,
    AdminRoleRead,
    AdminUserUpdate,
    RoleCreateRequest,
)
from src.schemas.permission import PermissionRead, PermissionUpdate
from src.schemas.product import ProductCreate, ProductRead, ProductUpdate
from src.schemas.role import RoleSummary
from src.schemas.user import UserRead
from src.services.security.passwords import get_password_hash, verify_password

settings = get_settings()
project_root = Path(__file__).resolve().parents[2]
product_images_directory = project_root / settings.assets_dir / "products"

PRODUCT_IMAGE_CONTENT_TYPES = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
}
PRODUCT_IMAGE_MAX_BYTES = 5 * 1024 * 1024
MANAGED_PRODUCT_PATH_PREFIX = "/assets/products/"
PROFILE_NAME_FIELDS = {"full_name", "user_f_name", "user_s_name", "user_m_name"}

ROLE_MANAGEMENT_PERMISSIONS = (
    "create_new_role",
    "update_role",
    "read_permision_the_role",
    "update_permision_the_role",
    "delete_role",
)
USER_MANAGEMENT_PERMISSIONS = (
    "check_user",
    "update_user",
    "delete_user",
    "recovery_user",
)
PRODUCT_MANAGEMENT_PERMISSIONS = (
    "create_new_product",
    "update_product",
    "delete_product",
)


class AdminService:
    def __init__(self, session: AsyncSession):
        self.session = session

    def get_access_context(self, actor: User) -> AdminAccessResponse:
        """Получить информацию о текущей роли и разрешениях администратора."""

        permission = self._get_permission(actor)
        return AdminAccessResponse(
            role=RoleSummary.model_validate(actor.role),
            permission=PermissionRead.model_validate(permission),
            can_manage_products=self._has_any_permission(permission, *PRODUCT_MANAGEMENT_PERMISSIONS),
            can_view_users=self._has_any_permission(permission, *USER_MANAGEMENT_PERMISSIONS),
            can_manage_users=self._has_any_permission(permission, "update_user", "delete_user", "recovery_user"),
            can_manage_roles=self._has_any_permission(permission, *ROLE_MANAGEMENT_PERMISSIONS),
        )

    async def list_products(self) -> list[ProductRead]:
        """Получить список всех продуктов, отсортированных по дате создания (новые - первыми) и названию (по алфавиту)."""

        result = await self.session.execute(
            select(Product).order_by(Product.create_at.desc(), Product.name_product.asc())
        )
        return [ProductRead.model_validate(product) for product in result.scalars().all()]

    async def create_product(self, data: ProductCreate, image: UploadFile | None, actor: User) -> ProductRead:
        """Создать новый продукт с указанными данными и изображением."""

        self._require_permission(actor, "create_new_product")
        saved_image_path = await self._save_product_image(data.name_product, image, required=True)

        product = Product(
            name_product=data.name_product,
            desc_product=data.desc_product,
            url_img_product=saved_image_path,
            price_product=data.price_product,
        )
        self.session.add(product)
        
        try:
            await self.session.flush()
        except Exception:
            # Если сохранение продукта не удалось, удаляем загруженное изображение, чтобы не оставлять мусор
            self._delete_product_image(saved_image_path)
            raise

        return ProductRead.model_validate(product)

    async def update_product(
        self,
        product_id: UUID,
        data: ProductUpdate,
        image: UploadFile | None,
        actor: User,
    ) -> ProductRead:
        """Обновить данные продукта и/или его изображение."""

        self._require_permission(actor, "update_product")
        product = await self._get_product(product_id)

        # Если продукт не найден, возвращаем ошибку 404
        if product is None:
            raise self._not_found("Product not found.")

        has_changes = False

        # Проверяем каждое поле на наличие изменений и обновляем продукт только при необходимости
        if data.name_product is not None and data.name_product != product.name_product:
            product.name_product = data.name_product
            has_changes = True

        if data.desc_product is not None and data.desc_product != product.desc_product:
            product.desc_product = data.desc_product
            has_changes = True

        if data.price_product is not None and data.price_product != product.price_product:
            product.price_product = data.price_product
            has_changes = True

        old_image_path = product.url_img_product
        new_image_path = None
        if image is not None:
            image_name_source = data.name_product or product.name_product
            new_image_path = await self._save_product_image(image_name_source, image, required=False)
            if new_image_path != product.url_img_product:
                product.url_img_product = new_image_path
                has_changes = True

        # Если изменений нет, удаляем загруженное изображение (если было) и возвращаем ошибку 400
        if not has_changes:
            if new_image_path is not None:
                self._delete_product_image(new_image_path)
            raise self._bad_request("No changes were provided for the product.")

        try:
            await self.session.flush()
        except Exception:
            if new_image_path is not None:
                self._delete_product_image(new_image_path)
            raise

        # Если обновление прошло успешно, удаляем старое изображение (если было изменено)
        if new_image_path is not None and old_image_path != new_image_path:
            self._delete_product_image(old_image_path)

        return ProductRead.model_validate(product)

    async def delete_product(self, product_id: UUID, actor: User) -> None:
        """Удалить продукт и его изображение."""

        self._require_permission(actor, "delete_product")

        # Получаем продукт из базы данных, чтобы узнать путь к его изображению для последующего удаления
        product = await self._get_product(product_id)
        if product is None:
            raise self._not_found("Product not found.")

        image_path = product.url_img_product
        await self.session.delete(product)
        await self.session.flush()
        self._delete_product_image(image_path)

    async def list_users(self, actor: User) -> list[UserRead]:
        """Получить список всех пользователей с их ролями"""
        self._require_any_permission(actor, *USER_MANAGEMENT_PERMISSIONS)

        # Получаем всех пользователей с их ролями, сортируя по дате обновления и создания
        result = await self.session.execute(
            select(User)
            .options(selectinload(User.role))
            .order_by(User.update_at.desc(), User.create_at.desc())
        )
        return [UserRead.model_validate(user) for user in result.scalars().all()]

    async def update_user(self, user_id: UUID, data: AdminUserUpdate, actor: User) -> UserRead:
        """Обновить данные пользователя, его пароль и/или роль."""

        # Требуем разрешение у текущего пользователя на обновление другого пользователя
        self._require_permission(actor, "update_user")
        user = await self._get_user_with_role(user_id)
        if user is None:
            raise self._not_found("User not found.")

        has_changes = False

        if data.user_login is not None and data.user_login != user.user_login:
            await self._ensure_unique_user_value(
                User.user_login,
                data.user_login,
                user.user_id,
                detail="Login already in use.",
            )
            user.user_login = data.user_login
            has_changes = True

        if data.user_email is not None and data.user_email != user.user_email:
            await self._ensure_unique_user_value(
                User.user_email,
                data.user_email,
                user.user_id,
                detail="Email already in use.",
            )
            user.user_email = data.user_email
            has_changes = True

        # Обновление имени пользователя
        if self._should_update_name(data):
            name_changed = False

            if data.user_f_name is not None and data.user_f_name != user.user_f_name:
                user.user_f_name = data.user_f_name
                name_changed = True

            if data.user_s_name is not None and data.user_s_name != user.user_s_name:
                user.user_s_name = data.user_s_name
                name_changed = True

            should_update_middle_name = "user_m_name" in data.model_fields_set or data.full_name is not None
            if should_update_middle_name and data.user_m_name != user.user_m_name:
                user.user_m_name = data.user_m_name
                name_changed = True

            has_changes = has_changes or name_changed

        # Обновление роли пользователя
        if data.role_id is not None and data.role_id != user.role_id:
            role = await self._get_role(data.role_id)
            if role is None:
                raise self._not_found("Role not found.")
            user.role_id = role.role_id
            has_changes = True
        
        # Если не было изменений, возвращаем ошибку 400
        if not has_changes:
            raise self._bad_request("No changes were provided for the user.")

        try:
            await self.session.flush()
        except IntegrityError as exc:

            # Если произошла ошибка целостности данных, возвращаем ошибку 409
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User data could not be updated because of a uniqueness conflict.",
            ) from exc
        
        # После успешного обновления данных пользователя, загружаем его заново, чтобы получить актуальную информацию о роли и других связанных данных
        updated_user = await self._get_user_with_role(user.user_id)
        if updated_user is None:
            raise self._not_found("User not found after update.")

        return UserRead.model_validate(updated_user)

    async def deactivate_user(self, user_id: UUID, actor: User) -> UserRead:
        """Деактивировать учетную запись пользователя, сделав ее неактивной."""

        # Требуем разрешение у текущего пользователя на удаление пользователя
        self._require_permission(actor, "delete_user")
        if actor.user_id == user_id:
            raise self._bad_request("You cannot deactivate your own account.")

        # Получаем пользователя из базы данных, чтобы проверить его текущий статус и затем деактивировать
        user = await self._get_user_with_role(user_id)
        if user is None:
            raise self._not_found("User not found.")
        if not user.user_is_active:
            raise self._bad_request("User is already deactivated.")

        # Деактивируем пользователя, установив флаг активности в False, и сохраняем изменения в базе данных
        user.user_is_active = False
        await self.session.flush()
        return UserRead.model_validate(user)

    async def restore_user(self, user_id: UUID, actor: User) -> UserRead:
        """Восстановить учетную запись пользователя, сделав ее активной."""

        # Требуем разрешение у текущего пользователя на восстановление пользователя
        self._require_permission(actor, "recovery_user")

        # Получаем пользователя из базы данных, чтобы проверить его текущий статус и затем восстановить
        user = await self._get_user_with_role(user_id)
        if user is None:
            raise self._not_found("User not found.")
        if user.user_is_active:
            raise self._bad_request("User is already active.")

        # Восстанавливаем пользователя, установив флаг активности в True, и сохраняем изменения в базе данных
        user.user_is_active = True
        await self.session.flush()
        return UserRead.model_validate(user)

    async def list_roles(self, actor: User) -> list[AdminRoleRead]:
        """Получить список всех ролей с их разрешениями и количеством пользователей в каждой роли."""

        # Требуем разрешение у текущего пользователя на управление ролями (хотя бы одно из разрешений, связанных с ролями)
        self._require_any_permission(actor, *ROLE_MANAGEMENT_PERMISSIONS)

        # Получаем все роли с их разрешениями и пользователями, сортируя по дате создания и названию
        result = await self.session.execute(
            select(Role)
            .options(
                selectinload(Role.permission),
                selectinload(Role.users),
            )
            .order_by(Role.create_at.asc(), Role.role_name.asc())
        )
        return [AdminRoleRead.from_role(role, users_count=len(role.users)) for role in result.scalars().all()]

    async def create_role(self, data: RoleCreateRequest, actor: User) -> AdminRoleRead:
        """Создать новую роль с указанным именем и разрешениями."""

        # Требуем разрешение у текущего пользователя на создание новой роли
        self._require_permission(actor, "create_new_role")
        await self._ensure_role_name_is_unique(data.role_name)

        # Создаем новую роль с указанными данными и сохраняем ее в базе данных
        role = Role(role_name=data.role_name)
        role.permission = Permission(**data.permission.model_dump())
        self.session.add(role)

        try:
            await self.session.flush()

        except IntegrityError as exc:
            # Если произошла ошибка целостности данных, возвращаем ошибку 409
            raise self._role_conflict_error() from exc
        
        # После успешного создания роли, загружаем ее заново, чтобы получить актуальную информацию о разрешениях и связанных данных
        created_role = await self._get_role_with_relations(role.role_id)
        if created_role is None:
            raise self._not_found("Role not found after creation.")

        return AdminRoleRead.from_role(created_role, users_count=len(created_role.users))

    async def rename_role(self, role_id: UUID, role_name: str, actor: User) -> AdminRoleRead:
        """Переименовать существующую роль, указав новое имя."""

        # Требуем разрешение у текущего пользователя на обновление роли
        self._require_permission(actor, "update_role")

        # Получаем роль из базы данных, чтобы проверить ее существование и затем переименовать
        role = await self._get_role_with_relations(role_id)
        if role is None:
            raise self._not_found("Role not found.")
        
        # Проверяем, что роль можно изменять (например, не является ли она ролью по умолчанию), и что новое имя отличается от текущего
        self._ensure_role_can_be_modified(role)
        if role.role_name == role_name:
            raise self._bad_request("New role name must be different from the current one.")
        
        # Проверяем, что новое имя роли уникально (не используется другой ролью).
        await self._ensure_role_name_is_unique(role_name, current_role_id=role.role_id)
        role.role_name = role_name

        try:
            await self.session.flush()

        except IntegrityError as exc:
            # Если произошла ошибка целостности данных, возвращаем ошибку 409
            raise self._role_conflict_error() from exc

        return AdminRoleRead.from_role(role, users_count=len(role.users))

    async def update_role_permissions(
        self,
        role_id: UUID,
        permission_data: PermissionUpdate,
        actor: User,
    ) -> AdminRoleRead:
        """Обновить разрешения существующей роли, указав новые значения разрешений."""

        # Требуем разрешение у текущего пользователя на обновление разрешений роли
        self._require_permission(actor, "update_permision_the_role")

        # Получаем роль из базы данных, чтобы проверить ее существование и затем обновить ее разрешения
        role = await self._get_role_with_relations(role_id)
        if role is None:
            raise self._not_found("Role not found.")
        

        # Проверяем, что разрешения роли можно изменять (например, роль не является ролью по умолчанию)
        self._ensure_role_can_be_modified(role)
        permission = role.permission
        if permission is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Permissions for the selected role are not configured.",
            )
        
        # Обновляем только те разрешения, которые были изменены, и сохраняем изменения в базе данных
        has_changes = False
        for field_name, field_value in permission_data.model_dump().items():
            if getattr(permission, field_name) != field_value:
                setattr(permission, field_name, field_value)
                has_changes = True

        # Если не было изменений, возвращаем ошибку 400
        if not has_changes:
            raise self._bad_request("No permission changes were provided.")

        try:
            await self.session.flush()

        except IntegrityError as exc:
            # Если произошла ошибка целостности данных, возвращаем ошибку 409
            raise self._role_conflict_error() from exc
        
        return AdminRoleRead.from_role(role, users_count=len(role.users))

    async def delete_role(self, role_id: UUID, actor: User) -> None:
        """Удалить существующую роль, указав ее идентификатор."""
        self._require_permission(actor, "delete_role")

        # Получаем роль из базы данных, чтобы проверить ее существование и затем удалить
        role = await self._get_role_with_relations(role_id)
        if role is None:
            raise self._not_found("Role not found.")

        # Проверяем, что роль можно удалять (например, не является ли она ролью по умолчанию) и что текущий пользователь не использует эту роль
        self._ensure_role_can_be_modified(role)
        if actor.role_id == role.role_id:
            raise self._bad_request("You cannot delete your current role.")

        # Перед удалением роли, которая может быть связана с пользователями, необходимо переназначить этих пользователей на другую роль (на роль по умолчанию). Затем удаляем роль и сохраняем изменения в базе данных.
        default_role = await self._get_role(DEFAULT_USER_ROLE_ID)
        if default_role is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Default user role is not configured.",
            )

        await self.session.execute(
            update(User)
            .where(User.role_id == role.role_id)
            .values(role_id=default_role.role_id)
        )
        await self.session.delete(role)
        await self.session.flush()

    def _get_permission(self, actor: User) -> Permission:
        """Получить объект разрешений для текущего пользователя на основе его роли."""

        permission = getattr(getattr(actor, "role", None), "permission", None)
        if permission is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Permissions for the current role are not configured.",
            )
        return permission

    def _require_permission(self, actor: User, permission_name: str) -> None:
        """Проверить, что у текущего пользователя есть определенное разрешение, и если нет - вернуть ошибку 403."""

        permission = self._get_permission(actor)
        if not getattr(permission, permission_name, False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )

    def _require_any_permission(self, actor: User, *permission_names: str) -> None:
        """Проверить, что у текущего пользователя есть хотя бы одно из указанных разрешений, и если нет - вернуть ошибку 403."""

        permission = self._get_permission(actor)
        if not self._has_any_permission(permission, *permission_names):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )

    @staticmethod
    def _has_any_permission(permission: Permission, *permission_names: str) -> bool:
        """Проверить, что у объекта разрешений есть хотя бы одно из указанных разрешений."""

        return any(getattr(permission, permission_name, False) for permission_name in permission_names)

    @staticmethod
    def _should_update_name(data: AdminUserUpdate) -> bool:
        """Проверить, что в данных обновления пользователя есть хотя бы одно поле, связанное с именем, и что оно было предоставлено."""

        return bool(data.model_fields_set & PROFILE_NAME_FIELDS)

    async def _get_product(self, product_id: UUID) -> Product | None:
        """Получить продукт по его идентификатору."""

        result = await self.session.execute(select(Product).where(Product.product_id == product_id))
        return result.scalar_one_or_none()

    async def _get_user_with_role(self, user_id: UUID) -> User | None:
        """Получить пользователя с его ролью по идентификатору пользователя."""

        result = await self.session.execute(
            select(User)
            .options(selectinload(User.role))
            .where(User.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def _get_role(self, role_id: UUID) -> Role | None:
        """Получить роль по ее идентификатору."""

        result = await self.session.execute(select(Role).where(Role.role_id == role_id))
        return result.scalar_one_or_none()

    async def _get_role_with_relations(self, role_id: UUID) -> Role | None:
        """Получить роль с ее разрешениями и пользователями по идентификатору роли."""

        result = await self.session.execute(
            select(Role)
            .options(selectinload(Role.permission), selectinload(Role.users))
            .where(Role.role_id == role_id)
        )
        return result.scalar_one_or_none()

    async def _ensure_unique_user_value(
        self,
        column: InstrumentedAttribute,
        value: str,
        current_user_id: UUID,
        *,
        detail: str,
    ) -> None:
        """Проверить, что значение в определенном столбце уникально среди всех пользователей, кроме текущего пользователя, и если нет - вернуть ошибку 409."""

        result = await self.session.execute(
            select(User.user_id).where((column == value) & (User.user_id != current_user_id))
        )
        if result.scalar_one_or_none() is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)

    async def _ensure_role_name_is_unique(self, role_name: str, *, current_role_id: UUID | None = None) -> None:
        """Проверить, что имя роли уникально среди всех ролей, кроме текущей роли (если указано), и если нет - вернуть ошибку 409."""

        filters = [func.lower(Role.role_name) == role_name.lower()]
        if current_role_id is not None:
            filters.append(Role.role_id != current_role_id)

        result = await self.session.execute(select(Role.role_id).where(*filters))
        if result.scalar_one_or_none() is not None:
            raise self._role_conflict_error()

    @staticmethod
    def _ensure_role_can_be_modified(role: Role) -> None:
        """Проверить, что роль можно изменять (не является ли роль по умолчанию), и если нет - вернуть ошибку 400."""

        if role.role_id == DEFAULT_USER_ROLE_ID:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The default user role cannot be renamed, deleted, or changed.",
            )

    async def _save_product_image(self, product_name: str, image: UploadFile | None, *, required: bool) -> str:
        """Сохранить изображение продукта на сервере и вернуть путь к сохраненному изображению"""

        if image is None:
            if required:
                raise self._bad_request("Product image is required.")
            raise self._bad_request("Product image was not provided.")

        extension = PRODUCT_IMAGE_CONTENT_TYPES.get((image.content_type or "").lower())
        if extension is None:
            raise self._bad_request("Only PNG, JPG, and JPEG images are supported.")

        content = await image.read()
        if not content:
            raise self._bad_request("Uploaded image is empty.")
        if len(content) > PRODUCT_IMAGE_MAX_BYTES:
            raise self._bad_request("Uploaded image must be 5 MB or smaller.")

        product_images_directory.mkdir(parents=True, exist_ok=True)

        filename = self._build_product_image_name(product_name, extension)
        file_path = product_images_directory / filename
        duplicate_index = 1
        while file_path.exists():
            filename = self._build_product_image_name(product_name, extension, suffix=str(duplicate_index))
            file_path = product_images_directory / filename
            duplicate_index += 1

        file_path.write_bytes(content)
        return f"{MANAGED_PRODUCT_PATH_PREFIX}{file_path.name}"

    @staticmethod
    def _build_product_image_name(product_name: str, extension: str, *, suffix: str | None = None) -> str:
        """Построить имя файла для изображения продукта на основе его названия, текущей даты для обеспечения уникальности. Имя файла будет в формате: YYYYMMDD_normalized-product-name[-suffix].extension."""
        slug = re.sub(
            r"[^0-9A-Za-z\u0410-\u042F\u0430-\u044F\u0401\u0451]+",
            "-",
            product_name.lower(),
        ).strip("-")
        slug = re.sub(r"-{2,}", "-", slug) or "product"
        date_prefix = datetime.now().strftime("%Y%m%d")
        suffix_part = f"-{suffix}" if suffix else ""
        return f"{date_prefix}_{slug}{suffix_part}.{extension}"

    @staticmethod
    def _delete_product_image(image_path: str | None) -> None:
        """Удалить изображение продукта с сервера, если путь к изображению соответствует ожидаемому формату и находится в управляемой директории.""" 

        if image_path is None or not image_path.startswith(MANAGED_PRODUCT_PATH_PREFIX):
            return

        candidate_path = (product_images_directory / image_path.removeprefix(MANAGED_PRODUCT_PATH_PREFIX)).resolve()
        try:
            candidate_path.relative_to(product_images_directory.resolve())
        except ValueError:
            return

        if candidate_path.exists() and candidate_path.is_file():
            candidate_path.unlink()

    @staticmethod
    def _bad_request(detail: str) -> HTTPException:
        """Вернуть ошибку 400 с указанным сообщением."""
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

    @staticmethod
    def _not_found(detail: str) -> HTTPException:
        """Вернуть ошибку 404 с указанным сообщением."""
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

    @staticmethod
    def _role_conflict_error() -> HTTPException:
        """Вернуть ошибку 409 для конфликтов, связанных с ролями"""
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role name already exists.")


def get_admin_service(session: AsyncSession = Depends(get_session)) -> AdminService:
    return AdminService(session)
