from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, SignUpForm
from .models import CartItem, Category, Order, OrderItem, Product


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created. Welcome!")
            return redirect("product-list")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


def product_list(request):
    products = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .order_by("name")
    )
    category_slug = request.GET.get("category", "").strip()
    query = request.GET.get("q", "").strip()
    if category_slug:
        products = products.filter(category__slug=category_slug)
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))

    return render(
        request,
        "store/product_list.html",
        {
            "products": products,
            "categories": Category.objects.all(),
            "selected_category": category_slug,
            "query": query,
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category"), slug=slug, is_active=True
    )
    return render(request, "store/product_detail.html", {"product": product})


@login_required
@require_POST
def add_to_cart(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    if product.stock == 0:
        messages.error(request, "This product is out of stock.")
        return redirect(product)

    item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    if not created:
        if item.quantity >= product.stock:
            messages.error(request, "No more stock is available for this product.")
            return redirect("cart")
        item.quantity += 1
        item.save(update_fields=["quantity"])
    messages.success(request, f"{product.name} added to your cart.")
    return redirect("cart")


@login_required
def cart(request):
    items = (
        CartItem.objects.filter(user=request.user)
        .select_related("product", "product__category")
        .order_by("added_at")
    )
    total = sum((item.line_total for item in items), Decimal("0.00"))
    return render(request, "store/cart.html", {"items": items, "total": total})


@login_required
@require_POST
def remove_from_cart(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, user=request.user)
    item.delete()
    messages.success(request, "Item removed from your cart.")
    return redirect("cart")


@login_required
@transaction.atomic
def checkout(request):
    items = list(
        CartItem.objects.filter(user=request.user)
        .select_related("product")
        .select_for_update()
    )
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("cart")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # Re-check stock inside the transaction before creating the order.
            for item in items:
                product = Product.objects.select_for_update().get(pk=item.product_id)
                if not product.is_active or item.quantity > product.stock:
                    messages.error(
                        request,
                        f"Only {product.stock} unit(s) of {product.name} are available.",
                    )
                    return redirect("cart")

            total = sum((item.line_total for item in items), Decimal("0.00"))
            order = Order.objects.create(
                user=request.user,
                shipping_address=form.cleaned_data["shipping_address"],
                total_amount=total,
            )
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    unit_price=item.product.price,
                )
                Product.objects.filter(pk=item.product_id).update(
                    stock=item.product.stock - item.quantity
                )
            CartItem.objects.filter(user=request.user).delete()
            messages.success(request, f"Order #{order.pk} placed successfully.")
            return redirect("order-list")
    else:
        form = CheckoutForm()

    total = sum((item.line_total for item in items), Decimal("0.00"))
    return render(request, "store/checkout.html", {"form": form, "items": items, "total": total})


@login_required
def order_list(request):
    # Customers see only their own orders. Staff with the view permission can
    # review every order through this same access-controlled view.
    if request.user.has_perm("store.view_order"):
        orders = Order.objects.all()
    else:
        orders = Order.objects.filter(user=request.user)
    orders = orders.prefetch_related("items__product").order_by("-created_at")
    return render(request, "store/order_list.html", {"orders": orders})


@login_required
@permission_required("store.change_order", raise_exception=True)
@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    status = request.POST.get("status")
    if status in Order.Status.values:
        order.status = status
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Order #{order.pk} updated to {order.get_status_display()}.")
    return redirect("order-list")
