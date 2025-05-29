from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.db.models import UniqueConstraint


User = get_user_model()


class Ingredient(models.Model):
    name = models.CharField(
        "Название",
        max_length=150,
    )
    measurement_unit = models.CharField(
        "Единица измерения",
        max_length=20
    )

    class Meta:
        verbose_name = "Ингредиент",
        verbose_name_plural = "Ингредиенты",
        ordering = ("name",)
        constraints = [
            UniqueConstraint(
                fields=["name", "measurement_unit"],
                name="unique_ingredient"
            )
        ]

    def __str__(self):
        return self.name


class Recipe(models.Model):
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="recipes",
        verbose_name="Автор",
    )
    name = models.CharField(
        "Название",
        max_length=256,
    )
    image = models.ImageField(
        "Картинка",
        upload_to="recipes/",
    )
    text = models.TextField("Текстовое описание")
    ingridients = models.ManyToManyField(
        Ingredient,
        through="RecipeIngredient",
        related_name="recipes",
        verbose_name="Ингредиенты",
    ),
    cooking_time = models.PositiveIntegerField(
        "Время приготовления",
        validators=[MinValueValidator(1)],
    )
    pub_date = models.DateTimeField(
        "Дата публикации",
        auto_now_add=True,
    )

    class Meta:
        verbose_name = "Рецепт",
        verbose_name_plural = "Рецепты",
        ordering = ("-pub_date",)

    def __str__(self):
        return self.name


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        verbose_name="Рецепт",
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        verbose_name="Ингредиент",
    )
    amount = models.PositiveIntegerField(
        "Количество",
        validators=[MinValueValidator(1)],
    )

    class Meta:
        verbose_name = "Количество ингредиента"
        verbose_name_plural = "Количество ингредиентов"
        constaints = [
            UniqueConstraint(
                fields=["recipe", "ingredient"],
                name="unique_recipe_ingredient"
            )
        ]
