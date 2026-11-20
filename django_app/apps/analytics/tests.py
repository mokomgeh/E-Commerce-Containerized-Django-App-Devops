"""
apps.analytics.tests
======================
Confirms product-view and search-query tracking actually writes rows,
since these are the raw data the recommendation engine depends on.
"""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Category, Department, Product

from .models import ProductView, SearchQuery


class TrackingTests(TestCase):
    def setUp(self):
        department = Department.objects.create(name="Electronics")
        category = Category.objects.create(department=department, name="Tablets")
        self.product = Product.objects.create(
            department=department, category=category, name="Tablet Pro",
            sku="TAB-001", price=Decimal("300.00"), stock_quantity=5,
        )

    def test_viewing_product_detail_creates_product_view(self):
        self.client.get(reverse("catalog:product_detail", kwargs={"slug": self.product.slug}))
        self.assertEqual(ProductView.objects.filter(product=self.product).count(), 1)

    def test_searching_creates_search_query_record(self):
        self.client.get(reverse("catalog:product_search"), {"q": "Tablet"})
        self.assertTrue(SearchQuery.objects.filter(query_text="Tablet").exists())
