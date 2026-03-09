import json
import queue

from datastar_py import ServerSentEventGenerator as SSE
from django.http import HttpResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from app.bus import bus
from app.domain.repositories import EventSourcedInvoiceRepository, StateBasedInvoiceRepository

state_repo = StateBasedInvoiceRepository()
event_repo = EventSourcedInvoiceRepository()

# In-memory references to the current demo invoice UIDs
_state_uid: str | None = None
_event_uid: str | None = None


def _render_invoices(uid: str | None) -> str:
    return f"""
    <div id="columns" class="columns">
        <div class="column">
            <h2>State-based <span class="tag">ORM</span></h2>
            {_render_state_invoice(uid)}
        </div>
        <div class="column">
            <h2>Event-sourced <span class="tag">Events</span></h2>
            {_render_event_invoice(uid)}
        </div>
    </div>
        """


def _render_state_invoice(state_uid: str | None) -> str:
    if state_uid is None:
        return '<div id="state-invoice"><em>No invoice yet.</em></div>'
    invoice = state_repo.get(state_uid)
    transports_html = (
        "".join(f"<li>{t}</li>" for t in invoice.transport_uids) or "<li><em>none</em></li>"
    )
    return f"""
    <div id="state-invoice">
        <p><strong>UID:</strong> {invoice.uid}</p>
        <p><strong>Document:</strong> {invoice.document_number}</p>
        <p><strong>Status:</strong> <span class="status status-{invoice.status}">{invoice.status}</span></p>
        <p><strong>Transports:</strong></p>
        <ul>{transports_html}</ul>
    </div>
    """


def _render_event_invoice(event_uid: str | None) -> str:
    if event_uid is None:
        return '<div id="event-invoice"><em>No invoice yet.</em></div>'
    invoice = event_repo.get(event_uid)
    raw_events = event_repo.get_events(event_uid)
    transports_html = (
        "".join(f"<li>{t}</li>" for t in invoice.transport_uids) or "<li><em>none</em></li>"
    )
    events_html = "".join(
        f"<li><code>v{e.version}</code> <strong>{e.event_type}</strong> — {e.event_data}</li>"
        for e in raw_events
    )
    return f"""
    <div id="event-invoice">
        <p><strong>UID:</strong> {invoice.uid}</p>
        <p><strong>Document:</strong> {invoice.document_number}</p>
        <p><strong>Status:</strong> <span class="status status-{invoice.status}">{invoice.status}</span></p>
        <p><strong>Transports:</strong></p>
        <ul>{transports_html}</ul>
        <hr>
        <p><strong>Event log:</strong></p>
        <ol>{events_html}</ol>
    </div>
    """


def index(request):
    return render(request, "index.html")


def updates(request):
    def stream():
        q = bus.subscribe()
        try:
            while True:
                try:
                    q.get(timeout=15)
                    yield SSE.patch_elements(_render_invoices(_state_uid))
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            bus.unsubscribe(q)

    return StreamingHttpResponse(stream(), content_type="text/event-stream")


@require_POST
def create_invoice(request):
    global _state_uid, _event_uid
    payload = json.loads(request.body)
    document_number = payload.get("document_number", "INV-001")

    state_invoice = state_repo.create(document_number)
    event_invoice = event_repo.create(document_number)

    _state_uid = state_invoice.uid
    _event_uid = event_invoice.uid

    bus.publish()
    return HttpResponse(status=204)


@require_POST
def add_transport(request):
    transport_uid = json.loads(request.body).get("transport_uid", "").strip()
    if not transport_uid or _state_uid is None or _event_uid is None:
        return HttpResponse(status=400)

    state_invoice = state_repo.get(_state_uid)
    state_invoice.add_transport(transport_uid)
    state_repo.save(state_invoice)

    event_invoice = event_repo.get(_event_uid)
    event_invoice.add_transport(transport_uid)
    event_repo.save(event_invoice)

    bus.publish()
    return HttpResponse(status=204)


@require_POST
def finalize_invoice(request):
    if _state_uid is None or _event_uid is None:
        return HttpResponse(status=400)

    state_invoice = state_repo.get(_state_uid)
    state_invoice.finalize()
    state_repo.save(state_invoice)

    event_invoice = event_repo.get(_event_uid)
    event_invoice.finalize()
    event_repo.save(event_invoice)

    bus.publish()
    return HttpResponse(status=204)
