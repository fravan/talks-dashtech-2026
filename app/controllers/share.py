from datastar_py import ServerSentEventGenerator as SSE
from datastar_py.consts import ElementPatchMode
from django.db import transaction
from django.http import StreamingHttpResponse
from django.template.loader import render_to_string


def merge_toast_success(msg: str) -> str:
    return SSE.patch_elements(
        elements=render_to_string("partials/toast_success.html", {"msg": msg}),
        selector="#i-am-toast",
        mode=ElementPatchMode.APPEND,
    )


def merge_toast_error(msg: str) -> str:
    return SSE.patch_elements(
        elements=render_to_string("partials/toast_error.html", {"msg": msg}),
        selector="#i-am-toast",
        mode=ElementPatchMode.APPEND,
    )


def sse_response(*events: str) -> StreamingHttpResponse:
    return StreamingHttpResponse(iter(events), content_type="text/event-stream")


def err_response(msg: str) -> StreamingHttpResponse:
    """Mark the current transaction for rollback and return an SSE error response."""
    transaction.set_rollback(True)
    return sse_response(merge_toast_error(msg))
