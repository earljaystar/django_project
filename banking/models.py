from django.db import models
from django.contrib.auth.models import User
import uuid


class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    customer_id = models.CharField(max_length=10, unique=True, default=uuid.uuid4().hex[:10].upper())
    phone_number = models.CharField(max_length=15)
    address = models.TextField()
    first_login = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} - {self.customer_id}"


class Account(models.Model):
    ACCOUNT_TYPES = (
        ('SAVINGS', 'Savings Account'),
        ('CHECKING', 'Checking Account'),
        ('FIXED', 'Fixed Deposit'),
    )

    account_number = models.CharField(max_length=15, unique=True, default=uuid.uuid4().hex[:15].upper())
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='accounts')
    account_type = models.CharField(max_length=10, choices=ACCOUNT_TYPES)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.account_number} - {self.customer.user.username}"


class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('DEPOSIT', 'Deposit'),
        ('WITHDRAWAL', 'Withdrawal'),
        ('TRANSFER', 'Transfer'),
        ('THIRD_PARTY', 'Third Party Transfer'),
    )

    transaction_id = models.CharField(max_length=15, unique=True, default=f"TXN-{uuid.uuid4().hex[:10].upper()}")
    from_account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='debits', null=True, blank=True)
    to_account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='credits', null=True, blank=True)
    third_party_account = models.CharField(max_length=15, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_type = models.CharField(max_length=15, choices=TRANSACTION_TYPES)
    description = models.TextField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.transaction_id} - {self.transaction_type} - {self.amount}"

    def user_can_view(self, user):
        """Check if user is authorized to view this transaction"""
        sender_ok = self.from_account and self.from_account.customer.user == user
        recipient_ok = self.to_account and self.to_account.customer.user == user
        return sender_ok or recipient_ok


class AuditTrail(models.Model):
    ACTION_TYPES = (
        ('LOGIN', 'User Login'),
        ('LOGOUT', 'User Logout'),
        ('PASSWORD_CHANGE', 'Password Change'),
        ('VIEW_BALANCE', 'Balance Check'),
        ('TRANSFER', 'Fund Transfer'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=20, choices=ACTION_TYPES)
    description = models.TextField()
    ip_address = models.GenericIPAddressField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.action} - {self.timestamp}"