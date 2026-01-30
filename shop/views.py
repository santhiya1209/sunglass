import razorpay
from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate, login as auth_login
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, get_object_or_404
from .models import Product, Category
from django.db.models import Q 
from django.shortcuts import render
from .models import Product, Category
from .filters import ProductFilter
from .forms import SignUpForm, OrderCreateForm
from .models import Product, Category, Order, OrderItem
from .cart import Cart

# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

# Home View
def home(request):
    categories = Category.objects.all()
    cart = Cart(request)
    return render(request, 'shop/home.html', {'categories': categories, 'cart': cart})

# About View
def about_view(request):
    categories = Category.objects.all()
    cart = Cart(request)
    return render(request, 'shop/about.html', {'categories': categories, 'cart': cart})

# Signup View
def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('shop:product_list')
    else:
        form = SignUpForm()
    cart = Cart(request)
    return render(request, 'shop/signup.html', {'form': form, 'cart': cart})

# Login View
def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            return redirect('shop:product_list')
    else:
        form = AuthenticationForm()
    cart = Cart(request)
    return render(request, 'shop/login.html', {'form': form, 'cart': cart})

# Logout View
def logout_view(request):
    logout(request)
    return redirect('shop:home')

# Product List
def product_list(request):
    categories = Category.objects.all()
    products = Product.objects.all()
    cart = Cart(request)
    return render(request, 'shop/product_list.html', {'categories': categories, 'products': products, 'cart': cart})

# Product Detail
def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    categories = Category.objects.all()
    cart = Cart(request)
    return render(request, 'shop/product_detail.html', {'product': product, 'categories': categories, 'cart': cart})

# Products by Category
def category_products(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(category=category)
    categories = Category.objects.all()
    cart = Cart(request)
    return render(request, 'shop/product_list.html', {
        'products': products,
        'categories': categories,
        'selected_category': category,
        'cart': cart
    })

# Cart Add
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    cart.add(product=product, quantity=quantity)
    return redirect(request.META.get('HTTP_REFERER', 'shop:product_list'))

# Cart Remove
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    return redirect(request.META.get('HTTP_REFERER', 'shop:cart_detail'))

# Cart Detail
def cart_detail(request):
    cart = Cart(request)
    categories = Category.objects.all()
    return render(request, 'shop/cart_detail.html', {'cart': cart, 'categories': categories})

# Checkout with Razorpay
def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        return redirect('shop:product_list')

    items = list(cart)
    total_amount = int(cart.get_total_price() * 100)  # Razorpay needs amount in paise

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.save()

            # Create order items
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['product'].price,
                    quantity=item['quantity']
                )

            # Create Razorpay order
            razorpay_order = razorpay_client.order.create(dict(
                amount=total_amount,
                currency='INR',
                payment_capture='0'  # manual capture
            ))

            order.razorpay_order_id = razorpay_order['id']
            order.save()

            categories = Category.objects.all()
            return render(request, 'shop/payment_page.html', {
                'order': order,
                'razorpay_order_id': razorpay_order['id'],
                'razorpay_key_id': settings.RAZORPAY_KEY_ID,
                'amount': total_amount,
                'currency': 'INR',
                'categories': categories,
                'cart': cart
            })
    else:
        form = OrderCreateForm()

    categories = Category.objects.all()
    return render(request, 'shop/checkout.html', {
        'cart': cart,
        'form': form,
        'categories': categories,
        'total': cart.get_total_price()
    })

# Payment Success
@csrf_exempt
def payment_success(request):
    if request.method == "POST":
        payment_id = request.POST.get('razorpay_payment_id')
        razorpay_order_id = request.POST.get('razorpay_order_id')
        signature = request.POST.get('razorpay_signature')

        order = get_object_or_404(Order, razorpay_order_id=razorpay_order_id)

        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': payment_id,
            'razorpay_signature': signature
        }

        try:
            # Verify payment
            razorpay_client.utility.verify_payment_signature(params_dict)
            order.paid = True
            order.razorpay_payment_id = payment_id
            order.save()

            # Clear cart
            cart = Cart(request)
            cart.clear()

            return redirect('shop:order_success', order_id=order.id)

        except razorpay.errors.SignatureVerificationError:
            return render(request, 'shop/payment_failed.html', {'order': order})

    return redirect('shop:product_list')

# Order Success
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'shop/order_success.html', {'order': order})

def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(stock__gt=0) # Start with all available products

    # --- Search functionality ---
    query = request.GET.get('q')
    if query:
        # Use Q objects to search multiple fields (title and description)
        products = products.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        ).distinct()
    # ---------------------------

    # --- Category filter (existing logic) ---
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    # ----------------------------------------

    context = {
        'category': category,
        'categories': categories,
        'products': products
    }
    return render(request, 'shop/product_list.html', context)

 # Import your filter class

def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(stock__gt=0)
    
    # Pass the products to the filter class and the request GET parameters
    product_filter = ProductFilter(request.GET, queryset=products)
    # The filtered data is available via the .qs property
    products = product_filter.qs

    context = {
        'category': category,
        'categories': categories,
        'products': products,
        'filter': product_filter, # Pass the filter object to the template
    }
    return render(request, 'shop/product_list.html', context)

from django.shortcuts import get_object_or_404, render
from .models import LegalPage

def legal_page_detail_view(request, slug):
    page = get_object_or_404(LegalPage, slug=slug)
    return render(request, 'legal_page_detail.html', {'page': page})
