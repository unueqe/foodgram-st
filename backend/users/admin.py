from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as UserAdminBase

from .models import User, Subscription


admin.site.empty_value_display = "Не задано"


@admin.register(User)
class UserAdmin(UserAdminBase):
    list_display = ("username", "email", "first_name", "last_name", "is_staff")
    search_fields = ("email", "username")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("subscriber", "author")
    search_fields = ("subscriber__username", "author__username")
