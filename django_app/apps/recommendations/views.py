"""
apps.recommendations.views
============================
A small JSON endpoint exposing recommendations, useful if you later want
to render a "recommended for you" widget via client-side JS (e.g. on the
cart page) without a full page reload.
"""
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from apps.catalog.models import Product

from .engine import related_products, trending_products


def product_recommendations(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    items = related_products(product, limit=int(request.GET.get("limit", 8)))
    return JsonResponse({
        "results": [
            {"name": p.name, "url": p.get_absolute_url(), "price": str(p.current_price)}
            for p in items
        ]
    })


def trending(request):
    items = trending_products(limit=int(request.GET.get("limit", 8)))
    return JsonResponse({
        "results": [
            {"name": p.name, "url": p.get_absolute_url(), "price": str(p.current_price)}
            for p in items
        ]
    })
