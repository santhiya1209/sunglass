from django.urls import path
from . import views
from django.urls import path
from django.contrib.auth import views as auth_views
from .views import legal_page_detail_view

app_name = 'shop'

urlpatterns = [
    

    path('', views.home, name='home'),                 
    path('about/', views.about_view, name='about'),    
    path('signup/', views.signup_view, name='signup'), 
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('products/', views.product_list, name='product_list'),
    path('category/<slug:slug>/', views.category_products, name='category_products'),
    
    path('password_reset/', auth_views.PasswordResetView.as_view(template_name='shop/password_reset_form.html'), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='shop/password_reset_done.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='shop/password_reset_confirm.html'), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='shop/password_reset_complete.html'), name='password_reset_complete'),
   
    # Cart URLs
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('checkout/', views.checkout, name='checkout'),
    path('payment-success/', views.payment_success, name='payment_success'),
    path('order-success/<int:order_id>/', views.order_success, name='order_success'),
   

    # Product detail last
    path('<slug:slug>/', views.product_detail, name='product_detail'),
    path('legal/<slug:slug>/', legal_page_detail_view, name='legal_page_detail')

    
]
