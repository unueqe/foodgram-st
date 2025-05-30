from django.urls import path, include
from rest_framework import routers

from api.views import CustomUserViewSet, RecipeViewSet, IngredientViewSet

app_name = "api"

router = routers.DefaultRouter()
router.register("users", CustomUserViewSet, basename="users")
router.register("recipes", RecipeViewSet, basename="recipes")
router.register("ingredients", IngredientViewSet, basename="ingredients")


urlpatterns = [
    path("", include(router.urls)),
    path("", include("djoser.urls")),
    path("auth/", include("djoser.urls.authtoken")),
]
