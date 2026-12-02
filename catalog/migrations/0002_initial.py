import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('catalog', '0001_initial'),
        ('taxonomy', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='idea',
            name='author',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name='authored_ideas',
                to=settings.AUTH_USER_MODEL, verbose_name='Автор',
            ),
        ),
        migrations.AddField(
            model_name='idea',
            name='category',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name='ideas',
                to='taxonomy.category', verbose_name='Категория',
            ),
        ),
        migrations.AddField(
            model_name='idea',
            name='selected_by',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name='selected_ideas', to=settings.AUTH_USER_MODEL, verbose_name='Выбрал',
            ),
        ),
        migrations.AddIndex(
            model_name='idea',
            index=models.Index(fields=['status', 'created_at'], name='idea_status_date'),
        ),
        migrations.AddConstraint(
            model_name='idea',
            constraint=models.CheckConstraint(
                condition=(models.Q(selected_by__isnull=True, status='не взята')
                           | models.Q(selected_by__isnull=False, status='взята')),
                name='idea_status_selection_consistent',
            ),
        ),
        migrations.AddConstraint(
            model_name='idea',
            constraint=models.UniqueConstraint(
                condition=models.Q(selected_by__isnull=False), fields=('selected_by',),
                name='one_selected_idea_per_user',
            ),
        ),
    ]
