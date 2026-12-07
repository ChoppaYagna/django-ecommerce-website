from decimal import Decimal

from django.core.management.base import BaseCommand

from store.models import Category, Product


class Command(BaseCommand):
    help = "Create a small set of demo categories and products."

    def handle(self, *args, **options):
        electronics, _ = Category.objects.get_or_create(
            slug="electronics", defaults={"name": "Electronics"}
        )
        books, _ = Category.objects.get_or_create(slug="books", defaults={"name": "Books"})
        products = [
            (electronics, "Wireless Mouse", "wireless-mouse", "Compact wireless mouse for everyday work.", "999.00", 25),
            (electronics, "Mechanical Keyboard", "mechanical-keyboard", "Backlit mechanical keyboard with tactile switches.", "3499.00", 12),
            (books, "Python for Data Analysis", "python-for-data-analysis", "A practical introduction to Python, Pandas and data workflows.", "1499.00", 18),
        ]
        for category, name, slug, description, price, stock in products:
            Product.objects.update_or_create(
                slug=slug,
                defaults={
                    "category": category,
                    "name": name,
                    "description": description,
                    "price": Decimal(price),
                    "stock": stock,
                    "is_active": True,
                },
            )
        self.stdout.write(self.style.SUCCESS("Demo products are ready."))
