from django.urls import path
from . import views

urlpatterns = [

    # Home
    path('', views.home, name='home'),

    # Products
    path('products/', views.product_list, name='product_list'),
    path('category/<slug:category_slug>/', views.product_list, name='product_list_by_category'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('new-arrivals/', views.new_arrivals, name='new_arrivals'),

    # Search
    path('search/', views.search, name='search'),

    # Cart
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),

    # Checkout
    path('checkout/', views.checkout, name='checkout'),
    path('payment/<int:order_id>/', views.payment, name='payment'),

    # Payment
    path('razorpay/verify/<int:order_id>/', views.razorpay_payment_verify, name='razorpay_payment_verify'),
    path('payment/success/<int:order_id>/', views.payment_success, name='payment_success'),

    # Orders
    path('my-orders/', views.my_orders, name='my_orders'),
    path('order-success/<int:order_id>/', views.order_success, name='order_success'),
    path('track/', views.track_order, name='track_order'),

    # User Profile
    path('profile/', views.profile, name='profile'),

    # Authentication
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Static Pages
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('categories/', views.categories, name='categories'),

    # Newsletter
    path('newsletter/', views.newsletter_subscribe, name='newsletter'),
]