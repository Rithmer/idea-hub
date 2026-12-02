from django.db import models


class IdeaQuerySet(models.QuerySet):
    """Повторно используемые выборки идей каталога."""

    def with_people_and_category(self):
        return self.select_related("category", "author", "selected_by")

    def available(self):
        return self.exclude(status=self.model.Status.TAKEN)

    def taken(self):
        return self.filter(status=self.model.Status.TAKEN)
