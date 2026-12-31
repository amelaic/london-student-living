from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def agent_required(role_code=None):
    """Autorise un agent connecté (et éventuellement un rôle précis)."""
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            if not (user.is_agent or user.is_superuser):
                raise PermissionDenied("Accès réservé aux agents.")
            if role_code and not user.has_role(role_code):
                raise PermissionDenied("Vous n'avez pas le rôle requis pour accéder à cette page.")
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator