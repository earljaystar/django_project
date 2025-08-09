import decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse, Http404
from .models import Customer, Account, Transaction, AuditTrail
from .forms import CustomLoginForm, SetPasswordForm, TransferForm, ThirdPartyTransferForm
from .utils import generate_transaction_id, generate_customer_info_pdf, generate_transfer_pdf, generate_audit_trail_pdf


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def log_audit(request, action, description):
    AuditTrail.objects.create(
        user=request.user,
        action=action,
        description=description,
        ip_address=get_client_ip(request)
    )


def login_view(request):
    if request.method == 'POST':
        form = CustomLoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            # Check if user is staff (admin)
            if user.is_staff:
                return redirect('/admin/')

            # Handle customer login
            customer, created = Customer.objects.get_or_create(
                user=user,
                defaults={
                    'phone_number': '000-000-0000',
                    'address': 'Not provided',
                }
            )

            if customer.first_login:
                log_audit(request, 'LOGIN', 'User logged in with default password')
                return redirect('set_password')
            else:
                log_audit(request, 'LOGIN', 'User logged in')
                return redirect('dashboard')
    else:
        form = CustomLoginForm()

    return render(request, 'login.html', {'form': form})


@login_required
def set_password_view(request):
    customer = get_object_or_404(Customer, user=request.user)

    if not customer.first_login:
        return redirect('dashboard')

    if request.method == 'POST':
        form = SetPasswordForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            customer.first_login = False
            customer.save()
            update_session_auth_hash(request, user)

            log_audit(request, 'PASSWORD_CHANGE', 'User changed default password')
            messages.success(request, 'Your password was successfully updated!')
            return redirect('dashboard')
    else:
        form = SetPasswordForm(request.user)

    return render(request, 'set_password.html', {'form': form})


@login_required
def dashboard_view(request):
    customer = get_object_or_404(Customer, user=request.user)
    accounts = Account.objects.filter(customer=customer)

    context = {
        'customer': customer,
        'accounts': accounts,
    }

    return render(request, 'dashboard.html', context)


@login_required
def account_detail_view(request, account_id):
    account = get_object_or_404(Account, id=account_id, customer__user=request.user)
    transactions = Transaction.objects.filter(
        from_account=account
    ) | Transaction.objects.filter(
        to_account=account
    ).order_by('-timestamp')

    log_audit(request, 'VIEW_BALANCE', f'User checked balance of account {account.account_number}')

    context = {
        'account': account,
        'transactions': transactions,
    }

    return render(request, 'account_detail.html', context)


@login_required
def transfer_view(request):
    if request.method == 'POST':
        form = TransferForm(request.user, request.POST)
        if form.is_valid():
            from_account = form.cleaned_data['from_account']
            to_account = form.cleaned_data['to_account']
            amount = form.cleaned_data['amount']
            description = form.cleaned_data['description']

            if from_account == to_account:
                messages.error(request, "You cannot transfer to the same account.")
                return redirect('transfer')

            if amount <= 0:
                messages.error(request, "Transfer amount must be greater than zero.")
                return redirect('transfer')

            if from_account.balance < amount:
                messages.error(request, "Insufficient funds for this transfer.")
                return redirect('transfer')

            with transaction.atomic():
                transaction_record = Transaction.objects.create(
                    transaction_id=generate_transaction_id(),
                    from_account=from_account,
                    to_account=to_account,
                    amount=amount,
                    transaction_type='TRANSFER',
                    description=description
                )

                from_account.balance -= amount
                to_account.balance += amount
                from_account.save()
                to_account.save()

            log_audit(
                request,
                'TRANSFER',
                f'Transfer of {amount} from {from_account.account_number} to {to_account.account_number}'
            )

            messages.success(request, "Transfer completed successfully.")
            return redirect('dashboard')
    else:
        form = TransferForm(request.user)

    return render(request, 'transfer.html', {'form': form})


@login_required
def third_party_transfer_view(request):
    if request.method == 'POST':
        form = ThirdPartyTransferForm(request.user, request.POST)
        if form.is_valid():
            from_account = form.cleaned_data['from_account']
            third_party_account = form.cleaned_data['third_party_account']
            amount = form.cleaned_data['amount']
            description = form.cleaned_data['description']

            third_party_exists = Account.objects.filter(account_number=third_party_account).exists()
            if not third_party_exists:
                messages.error(request, "The beneficiary account number does not exist.")
                return redirect('third_party_transfer')

            if amount <= 0:
                messages.error(request, "Transfer amount must be greater than zero.")
                return redirect('third_party_transfer')

            if from_account.balance < amount:
                messages.error(request, "Insufficient funds for this transfer.")
                return redirect('third_party_transfer')

            to_account = Account.objects.get(account_number=third_party_account)

            with transaction.atomic():
                transaction_record = Transaction.objects.create(
                    transaction_id=generate_transaction_id(),
                    from_account=from_account,
                    to_account=to_account,
                    third_party_account=third_party_account,
                    amount=amount,
                    transaction_type='THIRD_PARTY',
                    description=description
                )

                from_account.balance -= amount
                to_account.balance += amount
                from_account.save()
                to_account.save()

            log_audit(
                request,
                'TRANSFER',
                f'Third party transfer of {amount} from {from_account.account_number} to {third_party_account}'
            )

            messages.success(request, "Third party transfer completed successfully.")
            return redirect('dashboard')
    else:
        form = ThirdPartyTransferForm(request.user)

    return render(request, 'third_party_transfer.html', {'form': form})


@login_required
def logout_view(request):
    log_audit(request, 'LOGOUT', 'User logged out')
    logout(request)
    return redirect('home')


@login_required
def customer_info_pdf_view(request):
    customer = get_object_or_404(Customer, user=request.user)
    pdf = generate_customer_info_pdf(customer)

    if pdf:
        response = HttpResponse(pdf, content_type='application/pdf')
        filename = f"customer_info_{customer.customer_id}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    messages.error(request, "Error generating PDF.")
    return redirect('dashboard')


@login_required
def transfer_pdf_view(request, transaction_id):
    # Allow access if user is either sender OR recipient
    transaction = get_object_or_404(
        Transaction,
        transaction_id=transaction_id,
    )

    # Check if user is authorized (either sender or recipient)
    user_is_sender = transaction.from_account and transaction.from_account.customer.user == request.user
    user_is_recipient = transaction.to_account and transaction.to_account.customer.user == request.user

    if not (user_is_sender or user_is_recipient):
        raise Http404("You are not authorized to view this transaction")

    pdf = generate_transfer_pdf(transaction)

    if pdf:
        response = HttpResponse(pdf, content_type='application/pdf')
        filename = f"transfer_{transaction.transaction_id}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    messages.error(request, "Error generating PDF.")
    return redirect('dashboard')


@login_required
def audit_trail_pdf_view(request):
    pdf = generate_audit_trail_pdf(request.user)

    if pdf:
        response = HttpResponse(pdf, content_type='application/pdf')
        filename = f"audit_trail_{request.user.username}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    messages.error(request, "Error generating PDF.")
    return redirect('dashboard')


@login_required
def accounts_view(request):
    customer = get_object_or_404(Customer, user=request.user)
    accounts = Account.objects.filter(customer=customer)

    context = {
        'customer': customer,
        'accounts': accounts,
    }

    return render(request, 'accounts.html', context)