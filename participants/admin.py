"""Администрирование участников каталога и их связей с идеями."""
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from catalog.admin import IdeaInline


User = get_user_model()


class AuthoredIdeaInline(IdeaInline):
    fk_name = "author"
    verbose_name_plural = "Авторские идеи"


class SelectedIdeaInline(IdeaInline):
    fk_name = "selected_by"
    verbose_name_plural = "Выбранные идеи"


@admin.register(User)
class ParticipantAdmin(UserAdmin):
    list_display = ("id", "username", "name", "email", "is_staff", "is_active")
    list_display_links = ("id", "name")
    list_filter = ("is_staff", "is_active", "groups")
    search_fields = ("username", "name", "email")
    ordering = ("name", "pk")
    list_per_page = 20
    inlines = (AuthoredIdeaInline, SelectedIdeaInline)
    fieldsets = (
        *(UserAdmin.fieldsets or ()),
        ("Дополнительная информация", {"fields": ("name",)}),
    )
    add_fieldsets = (
        *UserAdmin.add_fieldsets,
        ("Дополнительная информация", {"fields": ("name", "email")}),
    )
