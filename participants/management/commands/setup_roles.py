"""Создание группы администраторов каталога с разрешениями на идеи."""
from django.core.management.base import BaseCommand, CommandError

from participants.roles import catalog_admins_group


class Command(BaseCommand):
    help = "Создаёт группу «Администраторы каталога» и назначает ей разрешения; повторный запуск безопасен."

    def handle(self, *args, **options):
        try:
            group = catalog_admins_group()
        except ValueError as error:
            raise CommandError(str(error)) from error

        codenames = ", ".join(group.permissions.order_by("codename").values_list("codename", flat=True))
        self.stdout.write(self.style.SUCCESS(f"Группа «{group.name}»: {codenames}."))
