from collections.abc import Callable
from typing import Any

from django.views import View


def action(method: str, route: str) -> Callable:
    """Mark a controller method as a routable action.

    Usage:
        @action(method="post", route="add-transport")
        def post_add_transport(self, request, **kwargs): ...
    """
    def decorator(fn: Callable) -> Callable:
        setattr(fn, "_action_method", method)
        setattr(fn, "_action_route", route)
        return fn
    return decorator


class ActionView(View):
    """Base view that dispatches to methods decorated with @action.

    For URL patterns with an `action_route` kwarg, it finds the matching
    @action-decorated method and calls it. Falls back to standard Django
    dispatch (get/post/...) when no action_route is present.
    """

    def dispatch(self, request, *args: Any, **kwargs: Any):
        action_route = kwargs.pop("action_route", None)
        if action_route:
            for name in dir(self):
                fn = getattr(self, name, None)
                if (
                    callable(fn)
                    and getattr(fn, "_action_route", None) == action_route
                    and getattr(fn, "_action_method", None) == request.method.lower()
                ):
                    return fn(request, *args, **kwargs)
            return self.http_method_not_allowed(request, *args, **kwargs)
        return super().dispatch(request, *args, **kwargs)
