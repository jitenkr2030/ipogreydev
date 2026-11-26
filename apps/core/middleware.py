"""
Audit middleware — records interesting actions to the audit log.
"""
from apps.core.models import AuditLog


class AuditMiddleware:
    """Logs API and key view calls to AuditLog. Lightweight — only records
    POST/PUT/PATCH/DELETE and any authenticated request to /api/."""

    EXEMPT_PREFIXES = (
        "/static/", "/admin/jsi18n/", "/__debug__/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if any(request.path.startswith(p) for p in self.EXEMPT_PREFIXES):
            return response
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return response
        if not getattr(request, "user", None) or not request.user.is_authenticated:
            return response
        if request.path.startswith("/api/"):
            action = AuditLog.Action.API_CALL
        elif request.method == "POST":
            action = AuditLog.Action.CREATE
        elif request.method in ("PUT", "PATCH"):
            action = AuditLog.Action.UPDATE
        else:
            action = AuditLog.Action.DELETE
        try:
            AuditLog.objects.create(
                actor=request.user,
                action=action,
                target_model="",
                summary=f"{request.method} {request.path[:200]}",
                ip_address=self._client_ip(request),
            )
        except Exception:
            # never break a request because of audit logging
            pass
        return response

    @staticmethod
    def _client_ip(request):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR")
