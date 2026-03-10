import json
import queue

from datastar_py import ServerSentEventGenerator as SSE
from django.http import HttpResponse, StreamingHttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from app.bus import bus
from app.controllers.base import ActionView, action
from app.controllers.share import merge_toast_error, sse_response
from app.domain.entities.base import Err
from app.domain.entities.invoice_repository import InvoiceNotFoundError
from app.domain.entities.transport_repository import TransportNotFoundError
from app.domain.repositories.django_invoices_repository import (
    EventSourcedInvoiceRepository,
    StateBasedInvoiceRepository,
)
from app.domain.repositories.django_transports_repository import DjangoTransportRepository
from app.domain.usecases.add_transport_to_invoice import AddTransportToInvoiceUseCase
from app.domain.usecases.finalize_invoice import FinalizeInvoiceUseCase


class InvoiceController(ActionView):
    def get(self, request, uid: str):
        return render(
            request, "invoice.html", {"uid": uid, "columns_html": _render_both_invoices(uid)}
        )

    @action(method="get", route="updates")
    def get_updates(self, _request, uid: str):
        def stream():
            q = bus.subscribe_invoice(uid)
            try:
                while True:
                    try:
                        q.get(timeout=15)
                        yield SSE.patch_elements(_render_both_invoices(uid))
                    except queue.Empty:
                        yield ": keepalive\n\n"
            finally:
                bus.unsubscribe_invoice(uid, q)

        return StreamingHttpResponse(stream(), content_type="text/event-stream")

    @action(method="post", route="add-transport")
    def post_add_transport(self, request, uid: str):
        body = json.loads(request.body)
        transport_uid = body.get("transport_uid", "").strip()
        if not transport_uid:
            return sse_response(merge_toast_error("Transport UID cannot be empty"))

        match AddTransportToInvoiceUseCase(
            StateBasedInvoiceRepository(), DjangoTransportRepository()
        ).execute(uid, transport_uid):
            case Err(InvoiceNotFoundError()):
                return sse_response(merge_toast_error("Invoice not found"))
            case Err(TransportNotFoundError()):
                return sse_response(merge_toast_error(f"Transport {transport_uid} not found"))
            case Err(_):
                return sse_response(merge_toast_error("Failed to add transport"))

        match AddTransportToInvoiceUseCase(
            EventSourcedInvoiceRepository(), DjangoTransportRepository()
        ).execute(uid, transport_uid):
            case Err(_):
                return sse_response(merge_toast_error("Failed to add transport"))

        bus.publish_invoice(uid)
        return HttpResponse(status=204)

    @action(method="post", route="finalize")
    def post_finalize_invoice(self, _request, uid: str):
        match FinalizeInvoiceUseCase(StateBasedInvoiceRepository()).execute(uid):
            case Err(InvoiceNotFoundError()):
                return sse_response(merge_toast_error("Invoice not found"))
            case Err(_):
                return sse_response(merge_toast_error("Failed to finalize invoice"))

        match FinalizeInvoiceUseCase(EventSourcedInvoiceRepository()).execute(uid):
            case Err(_):
                return sse_response(merge_toast_error("Failed to finalize invoice"))

        bus.publish_invoice(uid)
        return HttpResponse(status=204)


def _render_both_invoices(uid: str) -> str:
    [invoice, transports] = StateBasedInvoiceRepository().query_db(uid)
    events = EventSourcedInvoiceRepository().query_db(uid)

    return render_to_string(
        "partials/both_invoices_side_by_side.html",
        {
            "invoice": invoice,
            "transports": transports,
            "events": events,
        },
    )
