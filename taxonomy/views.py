"""Список категорий со счётчиками и подробная страница категории."""
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import DetailView

from catalog.queries import category_statistics
from idea_hub.utils import DataMixin
from taxonomy.models import Category


def categories(request: HttpRequest) -> HttpResponse:
    """Показывает категории с числом идей, включая пустые категории."""
    category_cards = [
        {"category": row, "count": row.count}
        for row in category_statistics()
    ]
    return render(request, "taxonomy/category_list.html",
                  {"category_cards": category_cards})


class CategoryDetailView(DataMixin, DetailView):
    """Показывает категорию и связанные идеи или возвращает страницу 404."""

    model = Category
    template_name = "taxonomy/category_detail.html"
    context_object_name = "category"
    pk_url_kwarg = "category_id"

    def get(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return render(request, "taxonomy/category_not_found.html", status=404)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        return self.get_mixin_context(
            context,
            title=self.object.name or "Без названия",
            ideas=self.object.ideas.with_people_and_category(),
        )
