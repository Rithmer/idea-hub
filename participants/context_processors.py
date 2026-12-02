from django.http import HttpRequest


def navigation_context(request: HttpRequest) -> dict[str, bool]:
    """Передаёт во все шаблоны признак администратора каталога для навигации."""
    return {
        "is_catalog_admin": request.user.is_authenticated and request.user.has_perm("catalog.change_idea"),
    }
