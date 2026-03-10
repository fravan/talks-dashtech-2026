import re
from collections.abc import Callable
from typing import Any

from django.views import View

_CONVERTERS = {
    "str": r"[^/]+",
    "int": r"[0-9]+",
    "slug": r"[-a-zA-Z0-9_]+",
    "uuid": r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
}


def _route_to_regex(route: str) -> re.Pattern:
    """Convert a Django-style route like 'foo/<str:bar>' into a compiled regex."""
    def replace(m: re.Match) -> str:
        converter, name = m.group(1), m.group(2)
        pattern = _CONVERTERS.get(converter, r"[^/]+")
        return f"(?P<{name}>{pattern})"

    pattern = re.sub(r"<(\w+):(\w+)>", replace, route)
    return re.compile(f"^{pattern}$")


def action(method: str, route: str) -> Callable:
    """Mark a controller method as a routable action.

    Usage:
        @action(method="post", route="add-transport")
        def post_add_transport(self, request, uid, **kwargs): ...

        @action(method="delete", route="remove-transport/<str:transport_uid>")
        def delete_remove_transport(self, request, uid, transport_uid): ...
    """
    def decorator(fn: Callable) -> Callable:
        setattr(fn, "_action_method", method)
        setattr(fn, "_action_route", route)
        setattr(fn, "_action_regex", _route_to_regex(route))
        return fn
    return decorator


class ActionView(View):
    """Base view that dispatches to methods decorated with @action.

    For URL patterns with an `action_route` kwarg, it finds the matching
    @action-decorated method and calls it, injecting any route captures as
    additional kwargs. Falls back to standard Django dispatch otherwise.
    """

    def dispatch(self, request, *args: Any, **kwargs: Any):
        action_route = kwargs.pop("action_route", None)
        if action_route:
            for name in dir(self):
                fn = getattr(self, name, None)
                if not callable(fn):
                    continue
                if getattr(fn, "_action_method", None) != request.method.lower():
                    continue
                regex: re.Pattern | None = getattr(fn, "_action_regex", None)
                if regex is None:
                    continue
                m = regex.match(action_route)
                if m:
                    return fn(request, *args, **kwargs, **m.groupdict())
            return self.http_method_not_allowed(request, *args, **kwargs)
        return super().dispatch(request, *args, **kwargs)
