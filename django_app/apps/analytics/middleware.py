"""
apps.analytics.middleware
===========================
Calls apps.analytics.services.track_session on every request so
UserSession rows stay up to date (last_seen_at, page_view_count) without
every view needing to remember to do it. Skips static/media/admin paths
to avoid polluting analytics with non-storefront traffic.
"""
from .services import track_session

_SKIP_PREFIXES = ("/static/", "/media/", "/admin/")


class SessionTrackingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith(_SKIP_PREFIXES):
            try:
                track_session(request)
            except Exception:
                # Analytics must never break the storefront. If tracking
                # fails for any reason (e.g. DB hiccup), log and continue
                # serving the actual page.
                import logging
                logging.getLogger(__name__).exception("Failed to track session")
        return self.get_response(request)
