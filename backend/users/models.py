from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    email = models.EmailField(
        "Электронная почта",
        unique=True,
    )
    username = models.CharField(
        "Никнейм",
        max_length=100,
        unique=True,
    )
    first_name = models.CharField(
        "Имя",
        max_length=150,
        unique=False,
    )
    last_name = models.CharField(
        "Фамилия",
        max_length=150,
        unique=False,
    )
    avatar = models.ImageField(
        "Аватар",
        upload_to="users/",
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
