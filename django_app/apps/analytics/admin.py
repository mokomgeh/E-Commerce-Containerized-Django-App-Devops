from django.contrib import admin

from .models import ProductView, PurchaseEvent, SearchQuery, UserSession


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("session_key", "user", "ip_address", "page_view_count", "started_at", "last_seen_at")
    search_fields = ("session_key", "user__username", "ip_address")
    list_filter = ("started_at",)


@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "session_key", "source", "viewed_at")
    list_filter = ("source", "viewed_at")
    search_fields = ("product__name", "session_key")


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = ("query_text", "results_count", "user", "created_at")
    search_fields = ("query_text",)
    list_filter = ("created_at",)


@admin.register(PurchaseEvent)
class PurchaseEventAdmin(admin.ModelAdmin):
    list_display = ("product", "order", "user", "quantity", "unit_price", "purchased_at")
    list_filter = ("purchased_at",)
