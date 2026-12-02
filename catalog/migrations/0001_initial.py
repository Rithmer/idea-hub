import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='Idea',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True, primary_key=True, serialize=False, verbose_name='ID',
                )),
                ('title', models.CharField(max_length=200, verbose_name='Название')),
                ('description', models.TextField(verbose_name='Описание')),
                ('image', models.ImageField(blank=True, upload_to='ideas/', verbose_name='Иллюстрация')),
                ('status', models.CharField(
                    choices=[('не взята', 'Свободна'), ('взята', 'Взята')], default='не взята',
                    help_text='Для взятой идеи укажите участника в поле «Выбрал».',
                    max_length=10, verbose_name='Статус',
                )),
                ('created_at', models.DateField(
                    default=django.utils.timezone.localdate, verbose_name='Дата создания',
                )),
            ],
            options={
                'verbose_name': 'Идея',
                'verbose_name_plural': 'Идеи',
                'ordering': ('-created_at', '-pk'),
                'permissions': [('release_idea', 'Может освобождать любые идеи')],
            },
        ),
    ]
