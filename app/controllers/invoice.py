import json
import queue

from datastar_py import ServerSentEventGenerator as SSE
from django.http import HttpResponse, StreamingHttpResponse
from django.shortcuts import render

from app.controllers.base import ActionView, action
from app.controllers.share import merge_toast_error, sse_response
from app.bus import bus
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
    transports_html = (
        "".join(f"<li>{t.transport_uid}</li>" for t in transports) or "<li><em>none</em></li>"
    )
    state_html = f"""
    <div id="state-invoice">
        <p><strong>UID:</strong> {invoice.uid}</p>
        <p><strong>Document:</strong> {invoice.document_number}</p>
        <p><strong>Status:</strong> <span class="status status-{invoice.status}">{invoice.status}</span></p>
        <p><strong>Transports:</strong></p>
        <ul>{transports_html}</ul>
    </div>
    """

    events_sourced = EventSourcedInvoiceRepository().query_db(uid)
    events_html = "".join(
        f"""<tr>
            <td><code>v{e.version}</code></td>
            <td>{e.created_at}</td>
            <td><strong>{e.event_type}</strong></td>
            <td>{e.event_data}</td>
        </tr>
        """
        for e in events_sourced
    )
    event_html = f"""
    <div id="event-invoice">
        <p><strong>Event log:</strong></p>
        <table>
        <thead>
            <tr>
                <th>Version</th>
                <th>Date</th>
                <th>Type</th>
                <th>Data</th>
            </tr>
        </thead>
        <tbody>
            {events_html}
        </tbody>
        </table>
    </div>
    """

    return f"""
    <div id="columns" class="columns">
        <div class="column">
            <h2>State-based <span class="tag">ORM</span></h2>
            {state_html}
        </div>
        <div class="column">
            <h2>Event-sourced <span class="tag">Events</span></h2>
            {event_html}
        </div>
    </div>
    """
