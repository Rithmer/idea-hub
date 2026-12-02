from typing import Any

from django.views.generic.base import ContextMixin

from idea_hub.constants import IDEAS_PER_PAGE


class DataMixin(ContextMixin):
    """Передаёт заголовок и дополнительные данные в шаблон, задаёт размер страницы списка."""

    title_page: str | None = None
    paginate_by: int | None = IDEAS_PER_PAGE

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)

        return self.get_mixin_context(context)

    def get_mixin_context(self, context: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        if self.title_page:
            context.setdefault("title", self.title_page)

        context.update(kwargs)

        return context
