from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db.models import UniqueConstraint

from foodgram.constants import (MAX_EMAIL_LENGTH, MAX_USERNAME_LENGTH,
                                MAX_FIRST_NAME_LENGTH, MAX_LAST_NAME_LENGTH)


class User(AbstractUser):
    email = models.EmailField(
        "Электронная почта",
        max_length=MAX_EMAIL_LENGTH,
        unique=True,
    )
    username = models.CharField(
        "Никнейм",
        max_length=MAX_USERNAME_LENGTH,
        unique=True,
        validators=[RegexValidator(regex=r"^[\w.@+-]+$")],
    )
    first_name = models.CharField(
        "Имя",
        max_length=MAX_FIRST_NAME_LENGTH,
        unique=False,
    )
    last_name = models.CharField(
        "Фамилия",
        max_length=MAX_LAST_NAME_LENGTH,
        unique=False,
    )
    avatar = models.ImageField(
        "Аватар",
        upload_to="users/avatars/",
        blank=True,
        null=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "first_name", "last_name"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ("username",)

    def __str__(self):
        return self.username


class Subscription(models.Model):
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="subscribers",
        verbose_name="Автор"
    )
    subscriber = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="subscriptions",
        verbose_name="Подписчик"
    )

    class Meta:
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"
        ordering = ("author",)
        constraints = [
            UniqueConstraint(
                fields=["author", "subscriber"],
                name="unique_subscribe"
            )
        ]

    def __str__(self):
        return f"{self.subscriber} подписан(а) на {self.author}"
