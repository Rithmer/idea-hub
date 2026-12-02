from django.core.exceptions import PermissionDenied
from django.http import HttpRequest

from participants.models import User


def signed_in_user(request: HttpRequest) -> User:
    """Возвращает участника запроса для представлений за login_required или LoginRequiredMixin."""
    if not isinstance(request.user, User):
        raise PermissionDenied("Действие доступно только после входа.")

    return request.user
