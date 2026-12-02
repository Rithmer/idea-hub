from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from idea_hub.utils import DataMixin
from participants.forms import ProfileForm, RegistrationForm
from participants.models import User
from participants.service import signed_in_user


class RegisterView(DataMixin, CreateView):
    """Создаёт учётную запись участника; пароль сохраняет UserCreationForm в виде хеша."""

    form_class = RegistrationForm
    template_name = "registration/register.html"
    success_url = reverse_lazy("participants:register_done")
    title_page = "Регистрация"


class RegisterDoneView(DataMixin, TemplateView):
    template_name = "registration/register_done.html"
    title_page = "Регистрация завершена"


class ProfileUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    """Показывает и сохраняет профиль текущего участника; чужой профиль открыть нельзя."""

    model = User
    form_class = ProfileForm
    template_name = "registration/profile.html"
    success_url = reverse_lazy("participants:profile")
    title_page = "Мой профиль"

    def get_object(self, queryset=None) -> User:
        return signed_in_user(self.request)
