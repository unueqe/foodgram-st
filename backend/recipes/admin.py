from django.contrib import admin

from .models import (Recipe, Ingredient, RecipeIngredient,
                     Favorite, ShoppingCart)


admin.site.empty_value_display = "Не задано"


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("name", "author", "favorites_count")
    search_fields = ("author__username", "name")
    inlines = (RecipeIngredientInline,)

    @admin.display(description="В избранном")
    def favorites_count(self, obj):
        return obj.is_favorited.count()


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("name", "measurement_unit")
    search_fields = ("name",)


class UserRecipeRelationAdmin(admin.ModelAdmin):
    list_display = ("user", "recipe")
    search_fields = ("user__username", "recipe__name")


@admin.register(Favorite)
class FavoriteAdmin(UserRecipeRelationAdmin):
    pass


@admin.register(ShoppingCart)
class ShoppingCartAdmin(UserRecipeRelationAdmin):
    pass
