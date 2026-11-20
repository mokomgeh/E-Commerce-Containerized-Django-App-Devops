"""
apps.analytics.models
=======================
Lightweight, first-party analytics: user sessions, product views, search
queries, and cart/checkout funnel events. This is intentionally *not* a
replacement for Google Analytics/Segment -- it's a small, queryable
dataset that lives in our own database so the recommendation engine and
admin dashboards can use it directly (e.g. "products this user viewed but
didn't buy", "top search terms with zero results").
"""
from django.conf import settings
from django.db import models


class UserSession(models.Model):
    """
    One row per browser session (tied to Django's session framework via
    session_key). Tracks when it started/was last seen, who it belongs to
    (nullable -- guests browse anonymously), and coarse device info.
    """
    session_key = models.CharField(max_length=40, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="analytics_sessions",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    landing_page = models.CharField(max_length=500, blank=True)
    referrer = models.CharField(max_length=500, blank=True)

    started_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    page_view_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-last_seen_at"]

    def __str__(self):
        who = self.user.username if self.user_id else "guest"
        return f"Session {self.session_key[:8]}... ({who})"


class ProductView(models.Model):
    """
    Records a single "user looked at this product detail page" event.
    Powers 'recently viewed' and the 'people who viewed this also viewed'
    recommendation strategy.
    """
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="view_events")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="product_views"
    )
    session_key = models.CharField(max_length=40, db_index=True)
    source = models.CharField(
        max_length=30, blank=True,
        help_text="Where the click came from, e.g. 'search', 'recommendation', 'category'.",
    )
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-viewed_at"]
        indexes = [models.Index(fields=["product", "viewed_at"])]

    def __str__(self):
        return f"View of {self.product_id} at {self.viewed_at:%Y-%m-%d %H:%M}"


class SearchQuery(models.Model):
    """Every search performed, plus how many results it returned."""
    query_text = models.CharField(max_length=255)
    results_count = models.PositiveIntegerField(default=0)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="search_queries"
    )
    session_key = models.CharField(max_length=40, db_index=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "search queries"

    def __str__(self):
        return f'"{self.query_text}" ({self.results_count} results)'


class PurchaseEvent(models.Model):
    """
    A denormalized, analytics-friendly record created whenever an
    OrderItem is paid for. We keep this separate from orders.OrderItem
    (the transactional source of truth) so analytics queries -- which can
    be heavy, ad-hoc, and run by non-critical-path code like dashboards --
    never risk locking or slowing down the order/checkout tables.
    """
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="purchase_events")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="purchase_events")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="purchase_events"
    )
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    purchased_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-purchased_at"]

    def __str__(self):
        return f"Purchase of {self.product_id} x{self.quantity}"
