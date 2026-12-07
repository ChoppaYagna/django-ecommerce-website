from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .models import CartItem, Category, Order, Product


class StoreFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="customer", email="customer@example.com", password="test-pass-123"
        )
        self.other = get_user_model().objects.create_user(
            username="other", email="other@example.com", password="test-pass-123"
        )
        category = Category.objects.create(name="Electronics", slug="electronics")
        self.product = Product.objects.create(
            category=category,
            name="Wireless Mouse",
            slug="wireless-mouse",
            description="Compact wireless mouse.",
            price=Decimal("999.00"),
            stock=3,
        )

    def test_product_list_and_search(self):
        response = self.client.get(reverse("product-list"), {"q": "mouse"})
        self.assertContains(response, "Wireless Mouse")

    def test_cart_requires_login(self):
        response = self.client.get(reverse("cart"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_checkout_creates_order_and_reduces_stock(self):
        self.client.force_login(self.user)
        self.client.post(reverse("add-to-cart", kwargs={"slug": self.product.slug}))
        self.client.post(reverse("add-to-cart", kwargs={"slug": self.product.slug}))
        response = self.client.post(
            reverse("checkout"), {"shipping_address": "BTM Layout, Bengaluru"}
        )
        self.assertRedirects(response, reverse("order-list"))
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.total_amount, Decimal("1998.00"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertFalse(CartItem.objects.filter(user=self.user).exists())

    def test_customer_cannot_see_another_customers_order(self):
        Order.objects.create(
            user=self.other,
            shipping_address="Private address",
            total_amount=Decimal("999.00"),
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("order-list"))
        self.assertNotContains(response, "Private address")
        self.assertContains(response, "No orders yet")

    def test_only_permitted_staff_can_update_order_status(self):
        order = Order.objects.create(
            user=self.user,
            shipping_address="BTM Layout, Bengaluru",
            total_amount=Decimal("999.00"),
        )
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("update-order-status", kwargs={"order_id": order.id}),
            {"status": Order.Status.SHIPPED},
        )
        self.assertEqual(response.status_code, 403)

        permission = Permission.objects.get(codename="change_order")
        self.user.user_permissions.add(permission)
        response = self.client.post(
            reverse("update-order-status", kwargs={"order_id": order.id}),
            {"status": Order.Status.SHIPPED},
        )
        self.assertRedirects(response, reverse("order-list"))
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.SHIPPED)
