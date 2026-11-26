"""Представления каталога, проверка параметров и постраничный вывод."""
from __future__ import annotations

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.forms import ModelForm
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseBase, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from catalog import queries
from catalog.forms import AvailableIdeaFilterForm, IdeaFilterForm, IdeaForm, SelectIdeaForm
from catalog.models import Idea, IdeaQuerySet
from catalog.parameters import integer_parameter
from idea_hub.utils import DataMixin
from participants.models import User
from participants.views import current_participant


def invalid_search(request: HttpRequest, message: str) -> HttpResponse:
    """Возвращает страницу с пояснением ошибки ввода и HTTP-статусом 400."""
    return render(request, "catalog/invalid_search.html", {"message": message}, status=400)


class IdeaListView(DataMixin, ListView):
    """Показывает каталог с фильтрами, сортировкой и сохранением параметров пагинации."""

    model = Idea
    template_name = "catalog/idea_list.html"
    context_object_name = "ideas"
    title_page = "Идеи"
    extra_context = {"heading": "Идеи для проектов"}
    ordering = queries.SORT_ORDERS["newest"]
    allow_empty = True

    def get(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        self.form = IdeaFilterForm(request.GET)

        if not self.form.is_valid():
            self.object_list = Idea.objects.none()
            context = self.get_context_data()
            return self.render_to_response(context, status=400)

        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return render(request, "404.html", status=404)

    def get_ordering(self) -> tuple[str, ...]:
        if "sort" in self.request.GET:
            return queries.SORT_ORDERS[self.form.cleaned_data["sort"]]

        return self.ordering

    def get_queryset(self) -> IdeaQuerySet:
        filters = self.form.cleaned_data

        return queries.filtered_ideas(
            q=filters["q"], category=filters["category"], author=filters["author"],
            status=filters["status"], created_at=filters["created_at"],
        ).order_by(*self.get_ordering())

    def get_paginate_by(self, queryset):
        if self.form.errors:
            return None

        return super().get_paginate_by(queryset)

    def paginate_queryset(self, queryset, page_size):
        page_number = self.request.GET.get(self.page_kwarg)

        if page_number:
            try:
                int(page_number)
            except ValueError:
                self.kwargs[self.page_kwarg] = 1

        return super().paginate_queryset(queryset, page_size)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paginator = context["paginator"]
        filters = self.form.cleaned_data
        filter_fields = ("q", "category", "author", "status", "created_at")
        context.update(
            form=self.form,
            total=paginator.count if paginator else 0,
            is_filtered=any(filters.get(field) for field in filter_fields),
        )

        return context


class IdeaDetailView(DataMixin, DetailView):
    """Показывает идею со связанными объектами или возвращает страницу 404."""

    model = Idea
    template_name = "catalog/idea_detail.html"
    context_object_name = "idea"
    pk_url_kwarg = "idea_id"

    def get(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return render(request, "catalog/idea_not_found.html", status=404)

    def get_queryset(self) -> IdeaQuerySet:
        return queries.idea_listing()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        participant = current_participant(self.request)

        return self.get_mixin_context(context, **idea_detail_context(self.object, participant))


def idea_detail_context(idea: Idea, participant: User | None):
    """Формирует данные карточки для просмотра и отображения ошибок выбора."""
    can_release = participant is not None and (participant.is_admin or idea.selected_by_id == participant.pk)

    return {
        "idea": idea,
        "title": idea.title or "Без названия",
        "created_at": idea.created_at,
        "participant": participant,
        "can_release": can_release,
    }


@method_decorator(require_http_methods(["GET", "POST"]), name="dispatch")
class IdeaCreateView(DataMixin, CreateView):
    """Создаёт идею от имени участника текущего сеанса."""

    model = Idea
    form_class = IdeaForm
    template_name = "catalog/idea_form.html"
    title_page = "Предложить идею"

    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponseBase:
        participant = current_participant(request)

        if participant is None:
            return redirect("participants:login")

        self.participant = participant

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form: ModelForm[Idea]) -> HttpResponse:
        form.instance.author = self.participant

        return super().form_valid(form)


@method_decorator(require_http_methods(["GET", "POST"]), name="dispatch")
class IdeaUpdateView(DataMixin, UpdateView):
    """Позволяет администратору каталога редактировать поля существующей идеи."""

    model = Idea
    form_class = IdeaForm
    template_name = "catalog/idea_form.html"
    context_object_name = "idea"
    pk_url_kwarg = "idea_id"
    title_page = "Редактировать идею"

    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponseBase:
        participant = current_participant(request)

        if participant is None or not participant.is_admin:
            self.get_object()

            if participant is None:
                return redirect("participants:login")

            raise PermissionDenied

        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form: ModelForm[Idea]) -> HttpResponse:
        self.object = form.save(commit=False)

        if form.changed_data:
            self.object.save(update_fields=form.changed_data)

        return HttpResponseRedirect(self.get_success_url())


@require_POST
def idea_select(request: HttpRequest, idea_id: int) -> HttpResponse:
    idea = get_object_or_404(queries.idea_listing(), pk=idea_id)
    participant = current_participant(request)
    if participant is None:
        return redirect("participants:login")
    form = SelectIdeaForm(request.POST, idea=idea, participant=participant)
    if form.is_valid():
        try:
            with transaction.atomic():
                selected = Idea.objects.available().filter(pk=idea_id).update(
                    status=Idea.Status.TAKEN, selected_by=participant,
                )
        except IntegrityError:
            form.add_error(None, "Вы уже выбрали идею. Сначала освободите её.")
        else:
            if selected:
                return redirect(idea)
            form.add_error(None, "Эту идею уже выбрали.")
        idea.refresh_from_db()

    context = idea_detail_context(idea, participant)
    context["selection_form"] = form

    return render(request, IdeaDetailView.template_name, context)


@require_POST
def idea_release(request: HttpRequest, idea_id: int) -> HttpResponse:
    idea = get_object_or_404(Idea, pk=idea_id)
    participant = current_participant(request)
    if participant is None:
        return redirect("participants:login")
    if idea.selected_by_id is not None and idea.selected_by_id != participant.pk and not participant.is_admin:
        raise PermissionDenied
    idea.release()
    return redirect(idea)


def available_ideas(request: HttpRequest) -> HttpResponse:
    """Показывает свободные идеи с поиском по названию, описанию и категории."""
    form = AvailableIdeaFilterForm(request.GET)
    if not form.is_valid():
        return render(request, "catalog/available.html", {"form": form}, status=400)
    ideas = queries.available_ideas(form.cleaned_data["q"], form.cleaned_data["category"])
    return render(request, "catalog/available.html", {"form": form, "ideas": ideas})


def selected_ideas(request: HttpRequest) -> HttpResponse:
    """Показывает занятые идеи и выбравших их участников."""
    return render(request, "catalog/selected.html", {"ideas": queries.selected_ideas()})


def authors(request: HttpRequest) -> HttpResponse:
    """Показывает участников и количество опубликованных ими идей."""
    return render(request, "catalog/authors.html", {"authors": queries.author_statistics()})


def statistics(request: HttpRequest) -> HttpResponse:
    """Показывает сводные показатели и категории, прошедшие заданный порог."""
    try:
        minimum = integer_parameter(request.GET, "minimum", 2, minimum=0)
    except ValueError as error:
        return invalid_search(request, str(error))
    context = {
        "totals": queries.idea_totals(),
        "user_totals": queries.user_totals(),
        "category_statistics": queries.category_statistics(),
        "author_statistics": queries.author_statistics(),
        "popular_categories": queries.popular_categories(minimum),
        "status_statistics": queries.status_statistics(),
        "minimum": minimum,
    }
    return render(request, "catalog/statistics.html", context)
