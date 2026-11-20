"""
apps.analytics.services
=========================
Small helper functions that other apps call to record events, so the
tracking logic (get-or-create session, resolve IP, etc.) lives in exactly
one place instead of being copy-pasted into every view that needs it.
"""
from django.db.models import F

from .models import ProductView, SearchQuery, UserSession


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def track_session(request):
    """
    Ensure a UserSession row exists for the current Django session and
    bump its last_seen_at/page_view_count. Cheap enough to call on every
    request (e.g. from middleware) or selectively on key pages.
    """
    if not request.session.session_key:
        request.session.save()  # force a session key to exist
    session_key = request.session.session_key

    session, created = UserSession.objects.get_or_create(
        session_key=session_key,
        defaults={
            "user": request.user if request.user.is_authenticated else None,
            "ip_address": _client_ip(request),
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:500],
            "landing_page": request.path,
            "referrer": request.META.get("HTTP_REFERER", "")[:500],
        },
    )
    if not created:
        # F() expression avoids a race condition between concurrent
        # requests reading-then-writing the same counter.
        UserSession.objects.filter(pk=session.pk).update(page_view_count=F("page_view_count") + 1)
        if request.user.is_authenticated and session.user_id is None:
            session.user = request.user
            session.save(update_fields=["user"])
    return session


def track_product_view(request, product, source=""):
    """Record that the current visitor viewed `product`."""
    if not request.session.session_key:
        request.session.save()
    ProductView.objects.create(
        product=product,
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key,
        source=source,
    )


def track_search(request, query_text, results_count):
    """Record a search query and how many results it returned."""
    if not query_text:
        return
    if not request.session.session_key:
        request.session.save()
    SearchQuery.objects.create(
        query_text=query_text,
        results_count=results_count,
        user=request.user if request.user.is_authenticated else None,
        session_key=request.session.session_key,
    )
