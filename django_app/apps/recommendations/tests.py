"""
apps.recommendations.tests
============================
Verifies each recommendation strategy returns sane results and, crucially,
never recommends the product itself.
"""
from decimal import Decimal

from django.test import TestCase

from apps.catalog.models import Category, Department, Product
from apps.orders.models import Order, OrderItem

from .engine import frequently_bought_together, related_products


class RecommendationEngineTests(TestCase):
    def setUp(self):
        department = Department.objects.create(name="Electronics")
        self.category = Category.objects.create(department=department, name="Laptops")
        self.product_a = Product.objects.create(
            department=department, category=self.category, name="Laptop A",
            sku="LA-001", price=Decimal("1000.00"), stock_quantity=5,
        )
        self.product_b = Product.objects.create(
            department=department, category=self.category, name="Laptop B",
            sku="LB-001", price=Decimal("900.00"), stock_quantity=5,
        )

    def test_related_products_excludes_self(self):
        results = list(related_products(self.product_a))
        self.assertNotIn(self.product_a, results)
        self.assertIn(self.product_b, results)

    def test_frequently_bought_together_uses_order_history(self):
        order = Order.objects.create(email="x@example.com")
        OrderItem.objects.create(order=order, product=self.product_a, product_name="A", product_sku="LA-001", unit_price=1000, quantity=1)
        OrderItem.objects.create(order=order, product=self.product_b, product_name="B", product_sku="LB-001", unit_price=900, quantity=1)

        results = list(frequently_bought_together(self.product_a))
        self.assertIn(self.product_b, results)
