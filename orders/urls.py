from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('create/', views.order_create, name='order_create'),
    path('coupon/apply/', views.coupon_apply, name='coupon_apply'),
    path('invoice/<int:order_id>/pdf/', views.order_invoice_pdf, name='order_invoice_pdf'),
]