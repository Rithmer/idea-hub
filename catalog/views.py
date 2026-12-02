"""Представления каталога, проверка параметров и постраничный вывод."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.forms import ModelForm
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods, require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from catalog import queries
from catalog.forms import (
    AvailableIdeaFilterForm, IdeaFilterForm, IdeaForm, OwnIdeaFilterForm, SelectIdeaForm,
)
from catalog.managers import IdeaQuerySet
from catalog.models import Idea
from catalog.parameters import integer_parameter
from idea_hub.utils import DataMixin
from catalog.constants import POPULAR_CATEGORY_MINIMUM
from participants.models import User
from participants.service import signed_in_user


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
    filter_form_class: type[OwnIdeaFilterForm] = IdeaFilterForm

    def get(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        self.form = self.filter_form_class(request.GET)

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
            q=filters["q"], category=filters["category"], author=filters.get("author"),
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


class MyIdeasView(LoginRequiredMixin, IdeaListView):
    """Показывает только идеи, которые текущий участник предложил или выбрал."""

    title_page = "Мои идеи"
    extra_context = {"heading": "Мои идеи"}
    filter_form_class = OwnIdeaFilterForm

    def get_queryset(self) -> IdeaQuerySet:
        user = self.request.user

        return super().get_queryset().filter(Q(author_id=user.pk) | Q(selected_by_id=user.pk))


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

        return self.get_mixin_context(context, **idea_detail_context(self.object, self.request.user))


def idea_detail_context(idea: Idea, user: User | AnonymousUser):
    """Формирует данные карточки и доступные текущему участнику действия."""
    is_author = idea.author_id == user.pk
    is_selector = idea.selected_by_id == user.pk

    return {
        "idea": idea,
        "title": idea.title or "Без названия",
        "created_at": idea.created_at,
        "can_edit": user.is_authenticated and (is_author or user.has_perm("catalog.change_idea")),
        "can_release": user.is_authenticated and (is_selector or user.has_perm("catalog.release_idea")),
    }


def editable_ideas(user: User | AnonymousUser) -> IdeaQuerySet:
    """Возвращает идеи, которые участник может редактировать: свои или все при праве change_idea."""
    if user.has_perm("catalog.change_idea"):
        return Idea.objects.all()

    return Idea.objects.filter(author_id=user.pk)


@method_decorator(require_http_methods(["GET", "POST"]), name="dispatch")
class IdeaCreateView(LoginRequiredMixin, DataMixin, CreateView):
    """Создаёт идею; автором на сервере назначается текущий участник."""

    model = Idea
    form_class = IdeaForm
    template_name = "catalog/idea_form.html"
    title_page = "Предложить идею"

    def form_valid(self, form: ModelForm[Idea]) -> HttpResponse:
        form.instance.author = signed_in_user(self.request)

        return super().form_valid(form)


@method_decorator(require_http_methods(["GET", "POST"]), name="dispatch")
class IdeaUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    """Редактирует идею автора; администратор каталога может редактировать любую идею."""

    model = Idea
    form_class = IdeaForm
    template_name = "catalog/idea_form.html"
    context_object_name = "idea"
    pk_url_kwarg = "idea_id"
    title_page = "Редактировать идею"

    def get_queryset(self) -> IdeaQuerySet:
        return editable_ideas(self.request.user)

    def form_valid(self, form: ModelForm[Idea]) -> HttpResponse:
        self.object = form.save(commit=False)

        if form.changed_data:
            self.object.save(update_fields=form.changed_data)

        return HttpResponseRedirect(self.get_success_url())


@login_required
@require_POST
def idea_select(request: HttpRequest, idea_id: int) -> HttpResponse:
    idea = get_object_or_404(queries.idea_listing(), pk=idea_id)
    participant = signed_in_user(request)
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


@login_required
@require_POST
def idea_release(request: HttpRequest, idea_id: int) -> HttpResponse:
    """Освобождает выбранную идею; чужую идею может освободить только участник с release_idea."""
    ideas = Idea.objects.taken()

    if not request.user.has_perm("catalog.release_idea"):
        ideas = ideas.filter(selected_by_id=request.user.pk)

    idea = get_object_or_404(ideas, pk=idea_id)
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
        minimum = integer_parameter(request.GET, "minimum", POPULAR_CATEGORY_MINIMUM, minimum=0)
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
