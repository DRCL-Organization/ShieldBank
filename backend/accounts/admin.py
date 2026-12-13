from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['email', 'first_name', 'last_name', 'is_staff']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['email']

    fieldsets = [
        (None, {'fields': ['email', 'password']}),
        ('Date personale', {'fields': ['first_name', 'last_name']}),
        ('Permisiuni', {'fields': ['is_active', 'is_staff', 'is_superuser']}),
    ]
    add_fieldsets = [
        (None, {'fields': ['email', 'first_name', 'last_name', 'password1', 'password2']}),
    ]
