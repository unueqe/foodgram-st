from rest_framework import serializers

from recipes.models import (Ingredient, Recipe, RecipeIngredient,
                            Favorite, ShoppingCart)
from foodgram.fields import Base64ImageField
from api.serializers import CustomUserSerializer


class IngredientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ingredient
        fields = ("id", "name", "measurement_unit")
        read_only_fields = ("name", "measurement_unit")


class IngredientInRecipeSerializer(serializers.ModelSerializer):
    id = serializers.ReadOnlyField(source="ingredient.id")
    name = serializers.ReadOnlyField(source="ingredient.name")
    measurement_unit = serializers.ReadOnlyField(
        source="ingredient.measurement_unit")

    class Meta:
        model = RecipeIngredient
        fields = ("id", "name", "measurement_unit", "amount")


class ShortRecipeSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(read_only=True)

    class Meta:
        model = Recipe
        fields = (
            "id",
            "name",
            "image",
            "cooking_time",
        )


class RecipeSerializer(serializers.ModelSerializer):
    author = CustomUserSerializer(read_only=True)
    ingredients = IngredientInRecipeSerializer(
        many=True,
        read_only=True,
        source="recipe_ingredients"
    )
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()
    image = serializers.ImageField(read_only=True)

    class Meta:
        model = Recipe
        fields = (
            "id",
            "author",
            "ingredients",
            "is_favorited",
            "is_in_shopping_cart",
            "name",
            "image",
            "text",
            "cooking_time",
        )

    def get_is_favorited(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.is_favorited.filter(user=request.user).exists()
        return False

    def get_is_in_shopping_cart(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.is_in_shopping_cart.filter(user=request.user).exists()
        return False


class RecipeIngredientCreateSerializer(serializers.ModelSerializer):
    id = serializers.PrimaryKeyRelatedField(
        queryset=Ingredient.objects.all(), source="ingredient"
    )
    amount = serializers.IntegerField(min_value=1)

    class Meta:
        model = RecipeIngredient
        fields = ("id", "amount")


class RecipeCreateSerializer(serializers.ModelSerializer):
    ingredients = RecipeIngredientCreateSerializer(many=True)
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = (
            "ingredients",
            "image",
            "name",
            "text",
            "cooking_time",
        )

    def validate_ingredients(self, value):
        if not value:
            raise serializers.ValidationError(
                "Необходимо указать ингредиенты.")
        ingredient_ids = [item["ingredient"].id for item in value]
        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise serializers.ValidationError(
                "Ингредиенты не должны повторяться.")
        return value

    def create_ingredients(self, recipe, ingredients):
        recipe_ingredients = [
            RecipeIngredient(
                recipe=recipe,
                ingredient=item["ingredient"],
                amount=item["amount"]
            ) for item in ingredients
        ]
        RecipeIngredient.objects.bulk_create(recipe_ingredients)

    def create(self, validated_data):
        ingredients_data = validated_data.pop("ingredients")
        recipe = Recipe.objects.create(**validated_data)
        self.create_ingredients(recipe, ingredients_data)

        return recipe

    def update(self, instance, validated_data):
        ingredients_data = validated_data.pop("ingredients", None)

        if ingredients_data is not None:
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()

            instance.recipe_ingredients.all().delete()
            self.create_ingredients(instance, ingredients_data)
            return instance
        else:
            raise serializers.ValidationError(
                "Необходимо указать ингредиенты."
            )

    def to_representation(self, instance):
        return RecipeSerializer(instance, context=self.context).data


class UserRecipeRelationSerializer(serializers.ModelSerializer):
    recipe = serializers.PrimaryKeyRelatedField(
        queryset=Recipe.objects.all(),
    )

    class Meta:
        fields = ("recipe",)

    def validate(self, data):
        user = self.context["request"].user
        recipe = data["recipe"]
        model = self.Meta.model

        if model.objects.filter(user=user, recipe=recipe).exists():
            if model == Favorite:
                raise serializers.ValidationError(
                    "Рецепт уже добавлен в избранное.")
            elif model == ShoppingCart:
                raise serializers.ValidationError(
                    "Рецепт уже в списке покупок.")
            else:
                raise serializers.ValidationError("Эта связь уже существует.")
        return data

    def create(self, validated_data):
        user = self.context["request"].user
        recipe = validated_data["recipe"]
        model = self.Meta.model
        return model.objects.create(user=user, recipe=recipe)

    def to_representation(self, instance):
        return ShortRecipeSerializer(
            instance.recipe, context=self.context).data


class FavoriteSerializer(UserRecipeRelationSerializer):
    class Meta:
        model = Favorite
        fields = UserRecipeRelationSerializer.Meta.fields


class ShoppingCartSerializer(UserRecipeRelationSerializer):
    class Meta:
        model = ShoppingCart
        fields = UserRecipeRelationSerializer.Meta.fields
