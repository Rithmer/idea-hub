"""Участники каталога идей."""
from django.contrib.auth.models import AbstractUser
from django.db import models

from idea_hub.constants import USER_NAME_MAX_LENGTH


class User(AbstractUser):
    """Участник каталога: учётная запись Django auth с именем для интерфейса."""

    name = models.CharField("Имя", max_length=USER_NAME_MAX_LENGTH)

    REQUIRED_FIELDS = ["email", "name"]

    class Meta:
        ordering = ("name", "pk")
        verbose_name = "Участник"
        verbose_name_plural = "Участники"

    def __str__(self) -> str:
        return self.name or self.username
