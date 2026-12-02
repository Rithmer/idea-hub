"""Проверки пользовательской подсистемы: регистрация, вход, профиль, пароли и права доступа."""
import re

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from catalog.models import Idea
from participants.models import User
from participants.roles import CATALOG_ADMINS


PASSWORD = "strong-pass-2026"


def signed_in(participant_id: int) -> Client:
    client = Client()
    client.force_login(User.objects.get(pk=participant_id))

    return client


def registration_data(**fields):
    return {
        "username": "olga", "name": "Ольга Новикова", "email": "olga@example.com",
        "password1": PASSWORD, "password2": PASSWORD, **fields,
    }


def test_registration_creates_hashed_account_and_opens_confirmation(client):
    response = client.post(reverse("participants:register"), registration_data())

    assert response.url == reverse("participants:register_done")
    user = User.objects.get(username="olga")
    assert user.name == "Ольга Новикова"
    assert user.email == "olga@example.com"
    assert user.password.startswith("pbkdf2_sha256$")
    assert user.check_password(PASSWORD)
    assert "Регистрация завершена" in client.get(response.url).content.decode()


@pytest.mark.parametrize("fields, field, message", [
    ({"username": "anna"}, "username", "уже существует"),
    ({"email": "ANNA@example.com"}, "email", "Этот адрес электронной почты уже используется."),
    ({"password2": "other-pass-2026"}, "password2", "не совпадают"),
    ({"email": "not-an-email"}, "email", "Введите правильный адрес электронной почты."),
    ({"password1": "Olga", "password2": "Olga"}, "password2", "Пароль не должен совпадать с логином."),
    ({"password1": "12345678", "password2": "12345678"}, "password2", "слишком широко распространён"),
])
def test_registration_rejects_invalid_data(client, fields, field, message):
    response = client.post(reverse("participants:register"), registration_data(**fields))

    assert response.status_code == 200
    assert message in " ".join(response.context["form"].errors[field])
    assert not User.objects.filter(name="Ольга Новикова").exists()


def test_login_redirects_to_next_and_logout_ends_session():
    client = Client()
    user = User.objects.get(pk=2)
    user.set_password(PASSWORD)
    user.save()
    my_ideas = reverse("catalog:my_ideas")

    assert client.get(my_ideas).url == f"{reverse('participants:login')}?next={my_ideas}"

    response = client.post(reverse("participants:login"), {
        "username": "anna", "password": PASSWORD, "next": my_ideas,
    })
    assert response.url == my_ideas
    navigation = client.get("/").content.decode()
    assert "Анна Смирнова" in navigation
    assert "Выйти" in navigation

    assert client.get(reverse("participants:logout")).status_code == 405
    assert client.post(reverse("participants:logout")).url == reverse("homepage:index")
    assert 'href="/participants/login/"' in client.get("/").content.decode()
    assert client.get(my_ideas).status_code == 302


def test_login_with_wrong_password_shows_error(client):
    response = client.post(reverse("participants:login"), {"username": "anna", "password": "wrong"})

    assert response.status_code == 200
    assert "Неверный логин или пароль." in response.content.decode()
    assert "_auth_user_id" not in client.session


def test_profile_changes_name_and_email_but_not_username():
    client = signed_in(2)

    response = client.post(reverse("participants:profile"), {
        "username": "hacker", "name": "Анна С.", "email": "new@example.com", "is_staff": "on",
    })

    assert response.url == reverse("participants:profile")
    user = User.objects.get(pk=2)
    profile = (user.username, user.name, user.email, user.is_staff)
    assert profile == ("anna", "Анна С.", "new@example.com", False)


def test_profile_rejects_email_of_another_participant():
    User.objects.filter(pk=3).update(email="ivan@example.com")

    data = {"name": "Анна", "email": "ivan@example.com"}
    response = signed_in(2).post(reverse("participants:profile"), data)

    assert "Этот адрес электронной почты уже используется." in response.context["form"].errors["email"]
    assert User.objects.get(pk=2).email == "anna@example.com"


def test_profile_requires_login(client):
    url = reverse("participants:profile")

    assert client.get(url).url == f"{reverse('participants:login')}?next={url}"


def test_password_change_keeps_session_and_replaces_password():
    user = User.objects.get(pk=2)
    user.set_password(PASSWORD)
    user.save()
    client = signed_in(2)

    response = client.post(reverse("participants:password_change"), {
        "old_password": PASSWORD, "new_password1": "brand-new-pass-77", "new_password2": "brand-new-pass-77",
    })

    assert response.url == reverse("participants:password_change_done")
    assert User.objects.get(pk=2).check_password("brand-new-pass-77")
    assert client.get(reverse("participants:profile")).status_code == 200


def test_password_reset_sends_link_that_sets_new_password_once(client):
    user = User.objects.get(pk=2)
    user.set_password(PASSWORD)
    user.save()

    response = client.post(reverse("participants:password_reset"), {"email": "anna@example.com"})

    assert response.url == reverse("participants:password_reset_done")
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.subject == "Восстановление пароля IdeaHub"
    assert message.to == ["anna@example.com"]
    link = re.search(r"http://testserver(/participants/password-reset/\S+/)", message.body).group(1)

    form_page = client.get(link, follow=True)
    assert form_page.context["validlink"]
    client.post(form_page.redirect_chain[-1][0], {
        "new_password1": "restored-pass-55", "new_password2": "restored-pass-55",
    })
    assert User.objects.get(pk=2).check_password("restored-pass-55")
    assert not client.get(link, follow=True).context["validlink"]


def test_password_reset_for_unknown_email_sends_nothing_and_looks_the_same(client):
    response = client.post(reverse("participants:password_reset"), {"email": "nobody@example.com"})

    assert response.url == reverse("participants:password_reset_done")
    assert mail.outbox == []


def test_my_ideas_lists_only_authored_and_selected_ideas():
    response = signed_in(3).get(reverse("catalog:my_ideas"))

    assert [idea.pk for idea in response.context["ideas"]] == [2]
    assert "author" not in response.context["form"].fields


def test_my_ideas_filters_cannot_reach_other_participants():
    response = signed_in(3).get(reverse("catalog:my_ideas"), {"author": 2, "category": 1})

    assert response.status_code == 200
    assert list(response.context["ideas"]) == []


def test_create_assigns_current_participant_as_author():
    client = signed_in(4)

    client.post(reverse("catalog:idea_create"), {
        "title": "Идея Марии", "description": "Описание", "category": 1, "author": 2,
    })

    assert Idea.objects.get(title="Идея Марии").author_id == 4


def test_participant_cannot_edit_foreign_idea_but_admin_can():
    url = reverse("catalog:idea_edit", args=[1])

    assert signed_in(3).post(url, {"title": "Чужая", "description": "x", "category": 1}).status_code == 404
    assert Idea.objects.get(pk=1).title == "Приложение для поиска волонтёрских проектов"
    assert signed_in(2).get(url).status_code == 200
    assert signed_in(1).get(url).status_code == 200


def test_edit_requires_login(client):
    url = reverse("catalog:idea_edit", args=[1])

    assert client.get(url).url == f"{reverse('participants:login')}?next={url}"


def test_participant_cannot_release_foreign_selection():
    response = signed_in(2).post(reverse("catalog:idea_release", args=[2]))

    assert response.status_code == 404
    assert Idea.objects.get(pk=2).selected_by_id == 3


def test_release_of_missing_idea_returns_404():
    assert signed_in(3).post(reverse("catalog:idea_release", args=[999])).status_code == 404


def test_catalog_admin_releases_foreign_selection_through_group_permission():
    response = signed_in(1).post(reverse("catalog:idea_release", args=[2]))

    assert response.url == reverse("catalog:idea_detail", args=[2])
    assert Idea.objects.get(pk=2).is_available


def test_anonymous_release_redirects_to_login(client):
    url = reverse("catalog:idea_release", args=[2])

    assert client.post(url).url == f"{reverse('participants:login')}?next={url}"
    assert Idea.objects.get(pk=2).selected_by_id == 3


def test_detail_shows_actions_by_ownership_and_role():
    assert signed_in(3).get("/ideas/2/").context["can_release"]
    assert not signed_in(2).get("/ideas/2/").context["can_release"]
    assert not signed_in(3).get("/ideas/1/").context["can_edit"]
    assert signed_in(1).get("/ideas/1/").context["can_edit"]


def test_group_membership_controls_permissions_and_badge():
    user = User.objects.get(pk=2)

    assert not user.has_perm("catalog.release_idea")
    assert "Администратор каталога" not in signed_in(2).get("/").content.decode()

    user.groups.add(User.objects.get(pk=1).groups.get(name=CATALOG_ADMINS))
    user = User.objects.get(pk=2)
    assert user.has_perm("catalog.change_idea") and user.has_perm("catalog.release_idea")
    assert "Администратор каталога" in signed_in(2).get("/").content.decode()

    user.groups.clear()
    assert not User.objects.get(pk=2).has_perm("catalog.change_idea")


def test_individual_permission_can_be_granted_and_revoked():
    permission = Permission.objects.get(codename="release_idea", content_type__app_label="catalog")
    user = User.objects.get(pk=4)

    user.user_permissions.add(permission)
    assert User.objects.get(pk=4).has_perm("catalog.release_idea")

    user.user_permissions.remove(permission)
    assert not User.objects.get(pk=4).has_perm("catalog.release_idea")


def test_setup_roles_assigns_catalog_permissions(capsys):
    call_command("setup_roles")

    assert "change_idea, release_idea, view_idea" in capsys.readouterr().out


def test_public_pages_stay_open_for_anonymous_visitors(client):
    for url in ["/", "/ideas/", "/ideas/1/", "/categories/", "/ideas/statistics/"]:
        assert client.get(url).status_code == 200
