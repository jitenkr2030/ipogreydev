"""API authentication & throttling (spec §11.4, §20)."""
import hashlib

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed, Throttled
from rest_framework.throttling import BaseThrottle

from apps.api_platform.models import APIKey


class APIKeyAuthentication(BaseAuthentication):
    """Authenticates requests via 'X-API-Key' header or ?api_key= param."""

    keyword = "X-API-Key"

    def authenticate(self, request):
        key = (
            request.META.get("HTTP_X_API_KEY")
            or request.GET.get("api_key")
            or request.POST.get("api_key")
        )
        if not key:
            return None  # fall through to JWT/Session
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        try:
            api_key = APIKey.objects.select_related("user").get(key_hash=key_hash)
        except APIKey.DoesNotExist:
            raise AuthenticationFailed("Invalid API key")
        if not api_key.is_active:
            raise AuthenticationFailed("API key revoked")
        # IP whitelist
        ip = self._client_ip(request)
        if not api_key.check_ip_allowed(ip):
            raise AuthenticationFailed(f"IP {ip} not allowed")
        request.api_key = api_key
        return (api_key.user, api_key)

    def authenticate_header(self, request):
        return self.keyword

    @staticmethod
    def _client_ip(request):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")


class APIKeyRateThrottle(BaseThrottle):
    """Simple per-key rate throttle using cache."""

    scope = "api_key"

    def get_cache_key(self, request, view):
        ident = None
        api_key = getattr(request, "api_key", None)
        if api_key:
            ident = f"key:{api_key.id}"
        elif request.user and request.user.is_authenticated:
            ident = f"user:{request.user.id}"
        else:
            ident = f"ip:{self._client_ip(request)}"
        return f"throttle:api:{ident}"

    def allow_request(self, request, view):
        # Simple in-memory; for prod swap to Redis
        from django.core.cache import cache
        key = self.get_cache_key(request, view)
        window = 3600  # 1 hour
        limit = 1000
        api_key = getattr(request, "api_key", None)
        if api_key:
            limit = api_key.daily_quota // 24 or 1000
        count = cache.get(key, 0) or 0
        if count >= limit:
            return False
        cache.set(key, count + 1, window)
        return True

    def wait(self):
        return 60

    @staticmethod
    def _client_ip(request):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")
