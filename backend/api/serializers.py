from django.contrib.auth import get_user_model

from rest_framework import serializers

from djoser.serializers import UserSerializer, UserCreateSerializer

from foodgram.fields import Base64ImageField
from foodgram.constants import (MIN_COOK_TIME, MAX_COOK_TIME,
                                MIN_AMOUNT, MAX_AMOUNT)

from users.models import Subscription
from recipes.models import (Ingredient, Recipe, RecipeIngredient,
                            Favorite, ShoppingCart)


User = get_user_model()


class CustomUserSerializer(UserSerializer):
    is_subscribed = serializers.SerializerMethodField()
    avatar = serializers.ImageField(read_only=True)

    class Meta:
        model = User
        fields = (
            "email",
            "id",
            "username",
            "first_name",
            "last_name",
            "is_subscribed",
            "avatar",
        )

    def get_is_subscribed(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return Subscription.objects.filter(
                subscriber=request.user, author=obj).exists()
        return False


class CustomUserCreateSerializer(UserCreateSerializer):
    class Meta(UserCreateSerializer.Meta):
        model = User
        fields = (
            "email",
            "id",
            "username",
            "first_name",
            "last_name",
            "password",
        )


class CustomUserCreateResponseSerializer(UserSerializer):
    class Meta:
        model = User
        fields = (
            "email",
            "id",
            "username",
            "first_name",
            "last_name",
        )


class SetAvatarSerializer(serializers.ModelSerializer):
    avatar = Base64ImageField(required=True)

    class Meta:
        model = User
        fields = ("avatar",)


class SetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(required=True, write_only=True)
    current_password = serializers.CharField(required=True, write_only=True)

    def validate_current_password(self, value):
        request = self.context["request"]
        if not request.user.check_password(value):
            raise serializers.ValidationError("Неверный текущий пароль.")
        return value

    def validate_new_password(self, value):
        return value

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


class SubscriptionSerializer(CustomUserSerializer):
    recipes = serializers.SerializerMethodField()
    recipes_count = serializers.SerializerMethodField()

    class Meta():
        model = User
        fields = CustomUserSerializer.Meta.fields + (
            "recipes",
            "recipes_count",
        )

    def get_recipes_count(self, obj):
        return obj.recipes.count()

    def get_recipes(self, obj):
        request = self.context.get("request")
        recipes_limit = request.query_params.get("recipes_limit")
        recipes_queryset = obj.recipes.all()

        if recipes_limit:
            try:
                recipes_limit = int(recipes_limit)
                if recipes_limit > 0:
                    recipes_queryset = recipes_queryset[:recipes_limit]
                else:
                    return []
            except ValueError:
                pass

        return ShortRecipeSerializer(
            recipes_queryset, many=True, context=self.context).data


class SubscriptionCreateSerializer(serializers.ModelSerializer):
    subscriber = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
    )
    author = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
    )

    class Meta:
        model = Subscription
        fields = ("author", "subscriber")
        validators = [
            serializers.UniqueTogetherValidator(
                queryset=Subscription.objects.all(),
                fields=("subscriber", "author"),
                message="Вы уже подписаны на этого автора"
            )
        ]

    def validate(self, data):
        user = data["subscriber"]
        author = data["author"]

        if user == author:
            raise serializers.ValidationError(
                "Вы не можете подписаться на самого себя")

        return data

    def create(self, validated_data):
        return Subscription.objects.create(**validated_data)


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
    amount = serializers.IntegerField(
        min_value=MIN_AMOUNT, max_value=MAX_AMOUNT
    )

    class Meta:
        model = RecipeIngredient
        fields = ("id", "amount")


class RecipeCreateSerializer(serializers.ModelSerializer):
    ingredients = RecipeIngredientCreateSerializer(many=True)
    image = Base64ImageField()
    cooking_time = serializers.IntegerField(
        min_value=MIN_COOK_TIME,
        max_value=MAX_COOK_TIME
    )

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
            if model == ShoppingCart:
                raise serializers.ValidationError(
                    "Рецепт уже в списке покупок.")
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
