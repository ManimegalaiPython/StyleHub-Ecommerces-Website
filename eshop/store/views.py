from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.contrib.auth.models import User
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta
import razorpay
import json
import re

from .models import Category, Product, Cart, CartItem, Order, PaymentOrder, NewsletterSubscriber

# ---------- Home / Product List ----------
def home(request):
    products = Product.objects.filter(available=True)[:8]
    categories = Category.objects.all()
    return render(request, 'store/home.html', {
        'products': products,
        'categories': categories
    })

def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    return render(request, 'store/product_list.html', {
        'category': category,
        'categories': categories,
        'products': products
    })

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, available=True)
    return render(request, 'store/product_detail.html', {'product': product})

def search(request):
    query = request.GET.get('q', '')
    products = Product.objects.filter(
        Q(name__icontains=query) | Q(description__icontains=query),
        available=True
    ) if query else []
    return render(request, 'store/search.html', {'products': products, 'query': query})




# ---------- Cart ----------
@login_required
def cart_detail(request):
    cart, created = Cart.objects.get_or_create(user=request.user, paid=False)
    return render(request, 'store/cart.html', {'cart': cart})

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, available=True)
    cart, created = Cart.objects.get_or_create(user=request.user, paid=False)
    cart_item, item_created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not item_created:
        cart_item.quantity += 1
        cart_item.save()
    messages.success(request, f'{product.name} added to cart.')
    return redirect('cart_detail')

@login_required
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart_item.delete()
    messages.success(request, 'Item removed from cart.')
    return redirect('cart_detail')

@login_required
def update_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
        else:
            cart_item.delete()
    return redirect('cart_detail')

@login_required
def checkout(request):
    cart = get_object_or_404(Cart, user=request.user, paid=False)

    if not cart.items.exists():
        messages.error(request, "Your cart is empty.")
        return redirect('cart_detail')

    # ✅ Check if order already exists
    order = Order.objects.filter(cart=cart).first()

    if request.method == 'POST':

        full_name = request.POST.get('full_name')
        address = request.POST.get('address')
        phone = request.POST.get('phone')

        if not order:
            order = Order.objects.create(
                user=request.user,
                cart=cart,
                full_name=full_name,
                address=address,
                phone=phone,
                paid=False,
                status='pending'
            )

        # ✅ Redirect to payment
        return redirect('payment', order_id=order.id)

    return render(request, 'store/checkout.html', {'cart': cart})

# ---------- Order Success ----------
@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    # Optional: prevent showing success page for unpaid orders
    if not order.paid:
        messages.error(request, 'Payment not completed yet.')
        return redirect('payment', order_id=order.id)

    return render(request, 'store/order_success.html', {'order': order})

# ---------- Authentication ----------
def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        email = request.POST['email']

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken')
        else:
            User.objects.create_user(
                username=username,
                password=password,
                email=email
            )

            messages.success(request, 'Registration successful. Please login.')
            return redirect('login')   # ✅ redirect to login page

    return render(request, 'store/register.html')

def login_view(request):
    next_url = request.GET.get('next') or request.POST.get('next') or 'home'
    error = None

    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect(next_url)
        else:
            error = 'Invalid username or password.'

    return render(request, 'store/login.html', {'next': next_url, 'error': error})

def logout_view(request):
    logout(request)
    messages.success(request, 'Logged out')
    return redirect('home')

# ---------- Static Pages ----------
def about(request):
    return render(request, 'store/about.html')

def contact(request):
    return render(request, 'store/contact.html')


def categories(request):
    categories = Category.objects.all().prefetch_related('products')
    # For each category, get distinct sizes from its products
    for category in categories:
        category.available_sizes = category.products.exclude(size__isnull=True)\
                                    .exclude(size='')\
                                    .values_list('size', flat=True)\
                                    .distinct().order_by('size')
    return render(request, 'store/categories.html', {'categories': categories})




# ---------- Newsletter ----------
def newsletter_subscribe(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        if email:
            if NewsletterSubscriber.objects.filter(email=email).exists():
                messages.info(request, 'This email is already subscribed.')
            else:
                NewsletterSubscriber.objects.create(email=email)
                messages.success(request, 'Thank you for subscribing!')
        else:
            messages.error(request, 'Please provide a valid email.')
        return redirect('home')
    return redirect('home')


@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by('-created')
    return render(request, 'store/my_orders.html', {'orders': orders})



@login_required
def profile(request):
    return render(request, 'store/profile.html')



def new_arrivals(request):
    last_month = timezone.now() - timedelta(days=30)
    products = Product.objects.filter(created__gte=last_month, available=True)
    return render(request, 'store/new_arrivals.html', {'products': products})



def track_order(request):
    order = None
    error = None
    order_id = request.GET.get('order_id') or request.POST.get('order_id')

    if order_id:
        # Remove any non‑digit characters (like '#', spaces, letters)
        clean_id = re.sub(r'\D', '', order_id)
        if not clean_id:
            error = "Invalid order ID. Please enter a valid number."
        else:
            try:
                order = Order.objects.get(id=clean_id, user=request.user)
            except Order.DoesNotExist:
                error = "Order not found or does not belong to you."
    return render(request, 'store/track_order.html', {'order': order, 'error': error})





def payment(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

    amount = int(order.cart.get_total_cost() * 100)

    razorpay_order = client.order.create({
        "amount": amount,
        "currency": "INR",
        "payment_capture": 1
    })

    payment_order = PaymentOrder.objects.create(
        order=order,
        razorpay_order_id=razorpay_order['id'],
        amount=amount
    )

    context = {
        "order": order,
        "payment_order": payment_order,
        "razorpay_key": settings.RAZORPAY_KEY_ID
    }

    return render(request, "store/payment.html", context)



@csrf_exempt
def razorpay_payment_verify(request, order_id):
    if request.method == "POST":
        order = Order.objects.get(id=order_id)
        data = json.loads(request.body)

        # Verify the payment signature
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        params_dict = {
            'razorpay_order_id': data.get('razorpay_order_id'),
            'razorpay_payment_id': data.get('razorpay_payment_id'),
            'razorpay_signature': data.get('razorpay_signature')
        }

        try:
            client.utility.verify_payment_signature(params_dict)
            order.paid = True
            order.status = "processing"
            order.save()
            return JsonResponse({'status': 'success'})
        except razorpay.errors.SignatureVerificationError:
            return JsonResponse({'status': 'failed'}, status=400)
    return JsonResponse({'status': 'invalid request'}, status=400)


# store/views.py

@login_required
def payment_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    return render(request, 'store/payment_success.html', {
        'order': order
    })