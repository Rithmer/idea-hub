"""Участники каталога идей."""
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import PermissionDenied
from django.db import models
from django.http import HttpRequest


class User(AbstractUser):
    """Участник каталога: учётная запись Django auth с именем для интерфейса."""

    name = models.CharField("Имя", max_length=150)

    REQUIRED_FIELDS = ["email", "name"]

    class Meta:
        ordering = ("name", "pk")
        verbose_name = "Участник"
        verbose_name_plural = "Участники"

    def __str__(self) -> str:
        return self.name or self.username


def signed_in_user(request: HttpRequest) -> User:
    """Возвращает участника запроса для представлений за login_required или LoginRequiredMixin."""
    if not isinstance(request.user, User):
        raise PermissionDenied("Действие доступно только после входа.")

    return request.user
