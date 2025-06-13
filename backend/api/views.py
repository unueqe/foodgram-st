import tempfile

from django.db.models import Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import (IsAuthenticated,
                                        IsAuthenticatedOrReadOnly,
                                        AllowAny)
from rest_framework.response import Response

from djoser.views import UserViewSet

from django_filters.rest_framework import DjangoFilterBackend

from recipes.models import (Recipe, Ingredient,
                            RecipeIngredient, Favorite, ShoppingCart)

from .filters import IngredientFilter, RecipeFilter
from .paginations import CustomPagination
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    CustomUserSerializer,
    CustomUserCreateSerializer,
    CustomUserCreateResponseSerializer,
    SetAvatarSerializer,
    SetPasswordSerializer,
    SubscriptionSerializer,
    SubscriptionCreateSerializer,
    IngredientSerializer,
    RecipeSerializer,
    RecipeCreateSerializer,
    FavoriteSerializer,
    ShoppingCartSerializer,
)


User = get_user_model()


class CustomUserViewSet(UserViewSet):
    queryset = User.objects.all()
    pagination_class = CustomPagination

    serializers = {
        "create": CustomUserCreateSerializer,
        "list": CustomUserSerializer,
        "retrieve": CustomUserSerializer,
        "subscriptions": SubscriptionSerializer,
        "subscribe": SubscriptionCreateSerializer,
        "set_avatar": SetAvatarSerializer,
        "set_password": SetPasswordSerializer
    }

    def get_serializer_class(self):
        return self.serializers.get(
            self.action,
            super().get_serializer_class()
        )

    def get_permissions(self):
        if self.action == "create":
            self.permission_classes = [AllowAny]
        elif self.action in ["set_password", "set_avatar",
                             "subscriptions", "subscribe", "me"]:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ["list", "retrieve"]:
            self.permission_classes = [AllowAny]
        else:
            self.permission_classes = [IsAuthenticatedOrReadOnly]

        return [permission() for permission in self.permission_classes]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)

        user_instance = User.objects.get(id=serializer.data["id"])
        response_serializer = CustomUserCreateResponseSerializer(
            user_instance, context={"request": request})
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers
        )

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[IsAuthenticated]
    )
    def subscriptions(self, request):
        authors = User.objects.filter(subscribers__subscriber=request.user)

        page = self.paginate_queryset(authors)
        if page is not None:
            serializer = self.get_serializer(
                page,
                many=True,
                context={"request": request}
            )
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(
            authors,
            many=True,
            context={"request": request}
        )
        return Response(serializer.data)

    @action(
        detail=True,
        methods=["post", "delete"],
        permission_classes=[IsAuthenticated]
    )
    def subscribe(self, request, id=None):
        author = get_object_or_404(User, id=id)

        if request.method == "POST":
            serializer = self.get_serializer(
                data={"author": author.id, "subscriber": request.user.id},
                context={"request": request}
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()

            response_serializer = SubscriptionSerializer(
                author,
                context={"request": request}
            )

            # if request.user == author:
            #     return Response(
            #         {"errors": "Вы не можете подписаться на самого себя."},
            #         status=status.HTTP_400_BAD_REQUEST
            #     )

            # subscription = request.user.subscriptions.filter(author=author)
            # if subscription.exists():
            #     return Response(
            #         {"errors": "Вы уже подписаны на этого автора."},
            #         status=status.HTTP_400_BAD_REQUEST
            #     )

            # Subscription.objects.create(
            #     subscriber=request.user,
            #     author=author
            # )
            # serializer = self.get_serializer(
            #     author,
            #     context={"request": request}
            # )
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )

        elif request.method == "DELETE":
            subscription = request.user.subscriptions.filter(author=author)
            if not subscription.exists():
                return Response(
                    {"errors": "Вы не подписаны на этого автора."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            subscription.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=["put", "delete"],
        permission_classes=[IsAuthenticated],
        url_path="me/avatar"
    )
    def set_avatar(self, request):
        user = request.user

        if request.method == "PUT":
            serializer = self.get_serializer(user, data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        elif request.method == "DELETE":
            if not user.avatar:
                return Response(
                    {"errors": "У пользователя нет аватара для удаления."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.avatar.delete(save=False)
            user.avatar = None
            user.save()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[IsAuthenticated]
    )
    def set_password(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        self.request.user.set_password(
            serializer.validated_data["new_password"])
        self.request.user.save()

        return Response(status=status.HTTP_204_NO_CONTENT)


class RecipeViewSet(viewsets.ModelViewSet):
    queryset = Recipe.objects.all()
    pagination_class = CustomPagination
    permission_classes = [IsAuthorOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_class = RecipeFilter

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return RecipeCreateSerializer
        return RecipeSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def create_user_recipe_relation(self, pk, request, serializer_class):
        recipe = get_object_or_404(Recipe, id=pk)
        serializer = serializer_class(
            data={"recipe": recipe.id},
            context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def delete_user_recipe_relation(self, pk, request, model, error_message):
        recipe = get_object_or_404(Recipe, pk=pk)
        instance = model.objects.filter(user=request.user, recipe=recipe)
        if not instance.exists():
            return Response(
                {"errors": error_message},
                status=status.HTTP_400_BAD_REQUEST
            )
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=["post", "delete"],
        permission_classes=[IsAuthenticated],
        url_path="favorite"
    )
    def favorite(self, request, pk=None):
        if request.method == "POST":
            return self.create_user_recipe_relation(
                pk, request, FavoriteSerializer
            )
        return self.delete_user_recipe_relation(
            pk, request, Favorite, "Рецепт не находится в избранном."
        )

    @action(
        detail=True,
        methods=["post", "delete"],
        permission_classes=[IsAuthenticated],
        url_path="shopping_cart"
    )
    def shopping_cart(self, request, pk=None):
        if request.method == "POST":
            return self.create_user_recipe_relation(
                pk, request, ShoppingCartSerializer
            )
        return self.delete_user_recipe_relation(
            pk, request, ShoppingCart, "Рецепт не находится в списке покупок."
        )

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[IsAuthenticated],
        url_path="download_shopping_cart"
    )
    def download_shopping_cart(self, request):
        recipe_ids = request.user.shopping_cart.values_list(
            "recipe_id", flat=True)
        ingredients = RecipeIngredient.objects.filter(
            recipe__id__in=recipe_ids
        ).values(
            "ingredient__name",
            "ingredient__measurement_unit"
        ).annotate(
            total_amount=Sum("amount")
        ).order_by("ingredient__name")

        if not ingredients.exists():
            return Response(
                {"errors": "Список покупок пуст."},
                status=status.HTTP_400_BAD_REQUEST
            )

        file_content = "\n".join(
            f"{item['ingredient__name']} "
            f"({item['ingredient__measurement_unit']}) — "
            f"{item['total_amount']}"
            for item in ingredients
        )
        temp_file = tempfile.NamedTemporaryFile(
            mode="wb+",
            delete=False,
            suffix=".txt"
        )
        temp_file.write(file_content.encode("utf-8"))
        temp_file.seek(0)

        return FileResponse(
            temp_file,
            as_attachment=True,
            filename="shoping_list.txt",
            content_type="text/plain; charset=utf-8"
        )

    @action(
        detail=True,
        methods=["get"],
        url_path="get-link"
    )
    def get_link(self, request, pk):
        instance = self.get_object()
        url = f"{request.get_host()}/s/{instance.id}"
        return Response(data={"short-link": url})


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_class = IngredientFilter
