from django.contrib import admin

from .models import Card


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ['account', 'network', 'pan_last4', 'expiry_month', 'expiry_year', 'status']
    list_filter = ['network', 'status']
    exclude = ['pan_encrypted']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
