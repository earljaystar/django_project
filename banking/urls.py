from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('set_password/', views.set_password_view, name='set_password'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('account/<int:account_id>/', views.account_detail_view, name='account_detail'),
    path('transfer/', views.transfer_view, name='transfer'),
    path('third_party_transfer/', views.third_party_transfer_view, name='third_party_transfer'),
    path('pdf/customer_info/', views.customer_info_pdf_view, name='customer_info_pdf'),
    path('pdf/transfer/<str:transaction_id>/', views.transfer_pdf_view, name='transfer_pdf'),
    path('pdf/audit_trail/', views.audit_trail_pdf_view, name='audit_trail_pdf'),
    path('accounts/', views.accounts_view, name='accounts'),
]