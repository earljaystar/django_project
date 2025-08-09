from django.contrib import admin
from .models import Customer, Account, Transaction, AuditTrail

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('customer_id', 'user', 'phone_number', 'first_login')
    search_fields = ('customer_id', 'user__username')

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('account_number', 'customer', 'account_type', 'balance', 'created_at')
    list_filter = ('account_type',)
    search_fields = ('account_number', 'customer__user__username')

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'transaction_type', 'from_account', 'to_account', 'third_party_account', 'amount', 'timestamp')
    list_filter = ('transaction_type',)
    search_fields = ('transaction_id', 'from_account__account_number', 'to_account__account_number')

@admin.register(AuditTrail)
class AuditTrailAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'ip_address', 'timestamp')
    list_filter = ('action',)
    search_fields = ('user__username',)