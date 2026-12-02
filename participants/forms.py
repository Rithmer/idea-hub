from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from participants.models import User


class LoginForm(AuthenticationForm):
    """Форма входа с подписями IdeaHub; проверку учётных данных выполняет AuthenticationForm."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Неверный логин или пароль.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Логин"
        self.fields["password"].label = "Пароль"


class RegistrationForm(UserCreationForm):
    """Регистрация участника с именем для интерфейса и обязательной почтой."""

    name = forms.CharField(label="Имя для отображения", max_length=150)
    email = forms.EmailField(label="Электронная почта", help_text="Понадобится для восстановления пароля.")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "name", "email")
        labels = {"username": "Логин"}

    def clean_email(self) -> str:
        email = self.cleaned_data["email"]

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Этот адрес электронной почты уже используется.")

        return email

    def clean_password2(self) -> str:
        # Совпадение паролей и валидаторы Django проверяет UserCreationForm.clean() после этого метода.
        password = self.cleaned_data["password2"]
        username = self.cleaned_data.get("username")

        if username and password and username.lower() == password.lower():
            raise forms.ValidationError("Пароль не должен совпадать с логином.")

        return password


class ProfileForm(forms.ModelForm):
    """Данные профиля, которые участник может менять сам; логин и права сюда не входят."""

    class Meta:
        model = User
        fields = ("name", "email")
        labels = {"name": "Имя для отображения", "email": "Электронная почта"}

    def clean_email(self) -> str:
        email = self.cleaned_data["email"]
        others = User.objects.exclude(pk=self.instance.pk)

        if email and others.filter(email__iexact=email).exists():
            raise forms.ValidationError("Этот адрес электронной почты уже используется.")

        return email
