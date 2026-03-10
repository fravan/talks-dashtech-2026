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
from app.domain.repositories.queries import DjangoORMQueries
from app.domain.usecases.add_transport_to_invoice import AddTransportToInvoiceUseCase
from app.domain.usecases.finalize_invoice import FinalizeInvoiceUseCase
from app.domain.usecases.remove_transport_from_invoice import RemoveTransportFromInvoiceUseCase


class InvoiceController(ActionView):
    queries = DjangoORMQueries()

    def get(self, request, uid: str):
        [invoice, transports] = self.queries.get_invoice_state(uid)
        events = self.queries.get_invoice_events(uid)
        projection = self.queries.get_invoice_projection(uid)
        return render(
            request,
            "invoice.html",
            {
                "uid": uid,
                "invoice": invoice,
                "transports": transports,
                "events": events,
                "projection": projection,
                "max_version": projection.version,
            },
        )

    @action(method="get", route="updates")
    def get_updates(self, _request, uid: str):
        def stream():
            q = bus.subscribe_invoice(uid)
            try:
                while True:
                    try:
                        q.get(timeout=15)
                        [invoice, transports] = self.queries.get_invoice_state(uid)
                        events = self.queries.get_invoice_events(uid)
                        projection = self.queries.get_invoice_projection(uid)
                        yield SSE.patch_elements(
                            render_to_string(
                                "invoice.html",
                                {
                                    "uid": uid,
                                    "invoice": invoice,
                                    "transports": transports,
                                    "events": events,
                                    "projection": projection,
                                    "max_version": projection.version,
                                },
                            )
                        )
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

    @action(method="delete", route="remove-transport/<str:transport_uid>")
    def delete_remove_transport(self, _request, uid: str, transport_uid: str):
        match RemoveTransportFromInvoiceUseCase(
            StateBasedInvoiceRepository(), DjangoTransportRepository()
        ).execute(uid, transport_uid):
            case Err(InvoiceNotFoundError()):
                return sse_response(merge_toast_error("Invoice not found"))
            case Err(TransportNotFoundError()):
                return sse_response(merge_toast_error(f"Transport {transport_uid} not found"))
            case Err(_):
                return sse_response(merge_toast_error("Failed to remove transport"))

        match RemoveTransportFromInvoiceUseCase(
            EventSourcedInvoiceRepository(), DjangoTransportRepository()
        ).execute(uid, transport_uid):
            case Err(_):
                return sse_response(merge_toast_error("Failed to remove transport"))

        bus.publish_invoice(uid)
        return HttpResponse(status=204)

    @action(method="get", route="replay")
    def get_replay(self, request, uid: str):
        signals = json.loads(request.GET.get("datastar", "{}"))
        version = int(signals.get("replay_version", 0))
        [invoice, max_version] = self.queries.get_projection_at_version(uid, version)
        html = render_to_string(
            "partials/replay.html", {"invoice": invoice, "max_version": max_version}
        )
        return sse_response(SSE.patch_elements(html))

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
