from django.contrib import admin

from .models import BankAccount, Transaction


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ['iban', 'owner', 'kind', 'balance', 'currency']
    list_filter = ['kind']
    search_fields = ['iban', 'owner__email', 'owner__last_name']
    readonly_fields = ['balance']


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'kind', 'from_account', 'to_account', 'amount', 'description']
    list_filter = ['kind']
    search_fields = ['description', 'from_account__iban', 'to_account__iban']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
