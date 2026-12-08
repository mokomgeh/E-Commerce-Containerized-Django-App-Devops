"""
apps.catalog.tests
====================
Covers the dynamic catalog's core guarantees: category nesting/descendant
resolution, product pricing logic, slug uniqueness, and the search/filter
system.
"""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Category, Department, Product


class CategoryTreeTests(TestCase):
    """The self-referential Category tree is what gives the catalog its
    'add a new category with zero code changes' flexibility -- so its
    descendant-resolution logic is worth testing directly."""

    def setUp(self):
        self.department = Department.objects.create(name="Electronics")
        self.electronics = Category.objects.create(department=self.department, name="Electronics")
        self.computers = Category.objects.create(department=self.department, name="Computers", parent=self.electronics)
        self.laptops = Category.objects.create(department=self.department, name="Laptops", parent=self.computers)

    def test_descendant_ids_includes_nested_children(self):
        ids = self.electronics.get_descendant_ids()
        self.assertIn(self.electronics.id, ids)
        self.assertIn(self.computers.id, ids)
        self.assertIn(self.laptops.id, ids)

    def test_leaf_category_has_no_extra_descendants(self):
        self.assertEqual(self.laptops.get_descendant_ids(), [self.laptops.id])

    def test_category_browsing_shows_nested_products(self):
        product = Product.objects.create(
            department=self.department, category=self.laptops, name="Gaming Rig",
            sku="GR-001", price=Decimal("999.00"), stock_quantity=5,
        )
        response = self.client.get(reverse("catalog:category_detail", kwargs={"slug": self.electronics.slug}))
        self.assertContains(response, "Gaming Rig")


class ProductPricingTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Fashion")
        self.category = Category.objects.create(department=self.department, name="Shirts")

    def test_product_on_sale_when_discount_lower(self):
        product = Product.objects.create(
            department=self.department, category=self.category, name="Tee",
            sku="TEE-001", price=Decimal("50.00"), discount_price=Decimal("40.00"), stock_quantity=10,
        )
        self.assertTrue(product.is_on_sale)
        self.assertEqual(product.current_price, Decimal("40.00"))
        self.assertEqual(product.discount_percent, 20)

    def test_product_not_on_sale_without_discount(self):
        product = Product.objects.create(
            department=self.department, category=self.category, name="Cap",
            sku="CAP-001", price=Decimal("20.00"), stock_quantity=10,
        )
        self.assertFalse(product.is_on_sale)
        self.assertEqual(product.current_price, Decimal("20.00"))

    def test_slug_uniqueness_auto_suffixed(self):
        p1 = Product.objects.create(
            department=self.department, category=self.category, name="Classic Shirt",
            sku="CS-001", price=Decimal("30.00"), stock_quantity=5,
        )
        p2 = Product.objects.create(
            department=self.department, category=self.category, name="Classic Shirt",
            sku="CS-002", price=Decimal("30.00"), stock_quantity=5,
        )
        self.assertNotEqual(p1.slug, p2.slug)


class ProductSearchFilterTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Electronics")
        self.category = Category.objects.create(department=self.department, name="Laptops")
        Product.objects.create(
            department=self.department, category=self.category, name="Budget Laptop",
            sku="BL-001", price=Decimal("400.00"), stock_quantity=5,
        )
        Product.objects.create(
            department=self.department, category=self.category, name="Premium Laptop",
            sku="PL-001", price=Decimal("1500.00"), stock_quantity=0,
        )

    def test_search_matches_name(self):
        response = self.client.get(reverse("catalog:product_search"), {"q": "Budget"})
        self.assertContains(response, "Budget Laptop")
        self.assertNotContains(response, "Premium Laptop")

    def test_price_range_filter(self):
        response = self.client.get(reverse("catalog:product_search"), {"max_price": "500"})
        self.assertContains(response, "Budget Laptop")
        self.assertNotContains(response, "Premium Laptop")

    def test_in_stock_only_filter_excludes_out_of_stock(self):
        response = self.client.get(reverse("catalog:product_search"), {"in_stock_only": "true"})
        self.assertContains(response, "Budget Laptop")
        self.assertNotContains(response, "Premium Laptop")
