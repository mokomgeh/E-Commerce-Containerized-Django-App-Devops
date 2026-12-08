"""
apps.recommendations.engine
=============================
Product recommendation strategies. Deliberately implemented as plain
query-based heuristics (no ML dependency) so the project runs anywhere
with zero extra infrastructure, while still demonstrating real recommender
concepts:

  * Content-based:      "related to this product" (same category)
  * Collaborative-ish:  "frequently bought together" (order co-occurrence)
  * Behavioral:         "recently viewed" (per-session/user browsing history)
  * Popularity-based:   "trending now" (views + purchases in a time window)

Each function returns a Product queryset, capped by `limit`, so callers
can slice/paginate/template them uniformly. Swapping any one of these for
a real ML model later (e.g. a matrix-factorization service) only requires
changing the body of that one function -- the call sites don't change.
"""
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from apps.analytics.models import ProductView
from apps.catalog.models import Product
from apps.orders.models import OrderItem


def related_products(product, limit=8):
    """
    Content-based recommendation: other active, in-stock products in the
    same category (falling back to the same department if the category
    doesn't have enough), ranked by rating then recency.
    """
    qs = (
        Product.objects.active()
        .filter(category=product.category)
        .exclude(pk=product.pk)
    )
    if qs.count() < limit:
        qs = (
            Product.objects.active()
            .filter(department=product.department)
            .exclude(pk=product.pk)
        )
    return qs.order_by("-average_rating", "-created_at")[:limit]


def frequently_bought_together(product, limit=6):
    """
    "Customers who bought this also bought..." Finds every order that
    contained `product`, then counts which *other* products showed up
    most often in those same orders.
    """
    order_ids = OrderItem.objects.filter(product=product).values_list("order_id", flat=True)
    co_purchased = (
        OrderItem.objects.filter(order_id__in=order_ids)
        .exclude(product=product)
        .values("product")
        .annotate(times_bought_together=Count("product"))
        .order_by("-times_bought_together")[:limit]
    )
    product_ids = [row["product"] for row in co_purchased]
    if not product_ids:
        # Cold start: no purchase history yet, fall back to related items.
        return related_products(product, limit=limit)

    # Preserve the ranking from the annotate() query above.
    products = Product.objects.active().in_bulk(product_ids)
    return [products[pid] for pid in product_ids if pid in products]


def recently_viewed(request, exclude_product=None, limit=8):
    """
    Behavioral recommendation built from this visitor's own browsing
    history (matched by authenticated user if logged in, otherwise by
    anonymous session key).
    """
    if request.user.is_authenticated:
        views = ProductView.objects.filter(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            return Product.objects.none()
        views = ProductView.objects.filter(session_key=session_key)

    if exclude_product:
        views = views.exclude(product=exclude_product)

    # Most-recently-viewed distinct products, most recent first.
    seen_ids = []
    for pid in views.order_by("-viewed_at").values_list("product_id", flat=True):
        if pid not in seen_ids:
            seen_ids.append(pid)
        if len(seen_ids) >= limit:
            break

    products = Product.objects.active().in_bulk(seen_ids)
    return [products[pid] for pid in seen_ids if pid in products]


def trending_products(limit=8, days=14):
    """
    Popularity-based recommendation: products with the most views in the
    last `days` days, active and in stock. Good for a homepage "Trending
    Now" rail with no personalization required.
    """
    since = timezone.now() - timedelta(days=days)
    return (
        Product.objects.active()
        .filter(view_events__viewed_at__gte=since)
        .annotate(recent_view_count=Count("view_events", filter=Q(view_events__viewed_at__gte=since)))
        .order_by("-recent_view_count", "-average_rating")[:limit]
    )
