from django.urls import path

from . import views

app_name = 'coupons'

urlpatterns = [
    path('coupon/apply/', views.apply_coupon, name='apply'),
    path('coupon/remove/', views.remove_coupon, name='remove'),
]
