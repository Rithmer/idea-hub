"""Главная страница каталога и общий обработчик ошибки 404."""
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView

from catalog.queries import idea_listing, idea_totals
from homepage.constants import LATEST_IDEAS_COUNT
from taxonomy.models import Category


def page_not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Возвращает общую страницу 404 без внутренних подробностей ошибки."""
    return render(request, "404.html", status=404)


class HomePageView(TemplateView):
    """Показывает последние идеи, категории и сводные счётчики."""

    template_name = "homepage/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        totals = idea_totals()
        context.update(
            ideas=idea_listing().order_by("-created_at", "-pk")[:LATEST_IDEAS_COUNT],
            categories=Category.objects.all(),
            total=totals["total"],
            available=totals["available"],
        )

        return context
