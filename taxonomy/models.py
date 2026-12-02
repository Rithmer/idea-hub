"""Модель категории программных проектов."""
from django.db import models
from django.urls import reverse

from idea_hub.constants import CATEGORY_NAME_MAX_LENGTH


class Category(models.Model):
    """Язык программирования, объединяющий идеи каталога."""

    name = models.CharField("Язык программирования", max_length=CATEGORY_NAME_MAX_LENGTH, unique=True)

    class Meta:
        ordering = ("name", "pk")
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("taxonomy:category_detail", kwargs={"category_id": self.pk})
