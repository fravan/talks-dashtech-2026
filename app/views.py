import json
import queue

from datastar_py import ServerSentEventGenerator as SSE
from django.http import HttpResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from app.bus import bus
from app.domain.repositories import EventSourcedInvoiceRepository, StateBasedInvoiceRepository, TransportRepository
from app.domain.usecases import CreateInvoiceUseCase

state_repo = StateBasedInvoiceRepository()
event_repo = EventSourcedInvoiceRepository()
transport_repo = TransportRepository()


def _render_invoices(uid: str) -> str:
    invoice = state_repo.get(uid)
    transports_html = (
        "".join(f"<li>{t}</li>" for t in invoice.transport_uids) or "<li><em>none</em></li>"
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

    es_invoice = event_repo.get(uid)
    raw_events = event_repo.get_events(uid)
    transports_html = (
        "".join(f"<li>{t}</li>" for t in es_invoice.transport_uids) or "<li><em>none</em></li>"
    )
    events_html = "".join(
        f"<li><code>v{e.version}</code> <strong>{e.event_type}</strong> — {e.event_data}</li>"
        for e in raw_events
    )
    event_html = f"""
    <div id="event-invoice">
        <p><strong>UID:</strong> {es_invoice.uid}</p>
        <p><strong>Document:</strong> {es_invoice.document_number}</p>
        <p><strong>Status:</strong> <span class="status status-{es_invoice.status}">{es_invoice.status}</span></p>
        <p><strong>Transports:</strong></p>
        <ul>{transports_html}</ul>
        <hr>
        <p><strong>Event log:</strong></p>
        <ol>{events_html}</ol>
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


def index(request):
    invoices = state_repo.list_all()
    transports = transport_repo.list_all()
    return render(request, "index.html", {"invoices": invoices, "transports": transports})


@require_POST
def create_transport(request):
    transport_repo.create()
    bus.publish_global()
    return HttpResponse(status=204)


def invoice_detail(request, uid: str):
    return render(request, "invoice.html", {"uid": uid, "columns_html": _render_invoices(uid)})


def updates(request):
    def stream():
        q = bus.subscribe_global()
        transports = transport_repo.list_all()
        transports_html = "".join(f"<li>{t}</li>" for t in transports) or "<li><em>none</em></li>"
        try:
            while True:
                try:
                    q.get(timeout=15)
                    transports = transport_repo.list_all()
                    transports_html = "".join(f"<li>{t}</li>" for t in transports) or "<li><em>none</em></li>"
                    yield SSE.patch_elements(f'<ul id="transport-list">{transports_html}</ul>')
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            bus.unsubscribe_global(q)

    return StreamingHttpResponse(stream(), content_type="text/event-stream")


def updates_invoice(request, uid: str):
    def stream():
        q = bus.subscribe_invoice(uid)
        try:
            while True:
                try:
                    q.get(timeout=15)
                    yield SSE.patch_elements(_render_invoices(uid))
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            bus.unsubscribe_invoice(uid, q)

    return StreamingHttpResponse(stream(), content_type="text/event-stream")


@require_POST
def create_invoice(request):
    payload = json.loads(request.body)
    document_number = payload.get("document_number", "INV-001")
    uid = CreateInvoiceUseCase().execute(document_number)
    bus.publish_global()

    def stream():
        yield SSE.execute_script(f"window.location.href = '/{uid}'")

    return StreamingHttpResponse(stream(), content_type="text/event-stream")


@require_POST
def add_transport(request, uid: str):
    transport_uid = json.loads(request.body).get("transport_uid", "").strip()
    if not transport_uid:
        return HttpResponse(status=400)

    state_invoice = state_repo.get(uid)
    state_invoice.add_transport(transport_uid)
    state_repo.save(state_invoice)

    event_invoice = event_repo.get(uid)
    event_invoice.add_transport(transport_uid)
    event_repo.save(event_invoice)

    bus.publish_invoice(uid)
    return HttpResponse(status=204)


@require_POST
def finalize_invoice(request, uid: str):
    state_invoice = state_repo.get(uid)
    state_invoice.finalize()
    state_repo.save(state_invoice)

    event_invoice = event_repo.get(uid)
    event_invoice.finalize()
    event_repo.save(event_invoice)

    bus.publish_invoice(uid)
    return HttpResponse(status=204)
