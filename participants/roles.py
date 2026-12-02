"""Группа администраторов каталога и её разрешения."""
from django.contrib.auth.models import Group, Permission


CATALOG_ADMINS = "Администраторы каталога"
CATALOG_ADMIN_PERMISSIONS = ("view_idea", "change_idea", "release_idea")


def catalog_admins_group() -> Group:
    """Создаёт группу администраторов каталога и задаёт ей разрешения на идеи."""
    group, _ = Group.objects.get_or_create(name=CATALOG_ADMINS)
    permissions = Permission.objects.filter(
        content_type__app_label="catalog", codename__in=CATALOG_ADMIN_PERMISSIONS,
    )

    if permissions.count() != len(CATALOG_ADMIN_PERMISSIONS):
        raise ValueError("Разрешения каталога не найдены. Сначала выполните migrate.")

    group.permissions.set(permissions)

    return group
