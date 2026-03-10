import queue

from datastar_py import ServerSentEventGenerator as SSE
from django.http import StreamingHttpResponse
from django.shortcuts import render

from app.bus import bus
from app.domain.repositories.django_invoices_repository import (
    EventSourcedInvoiceRepository,
    StateBasedInvoiceRepository,
)
from app.domain.repositories.django_transports_repository import DjangoTransportRepository

state_repo = StateBasedInvoiceRepository()
event_repo = EventSourcedInvoiceRepository()
transport_repo = DjangoTransportRepository()


def index(request):
    invoices = state_repo.query_all_db()
    transports = transport_repo.query_all_db()
    return render(request, "index.html", {"invoices": invoices, "transports": transports})


def updates(request):
    def stream():
        q = bus.subscribe_global()
        try:
            while True:
                try:
                    q.get(timeout=15)
                    invoices = state_repo.query_all_db()
                    transports = transport_repo.query_all_db()
                    # TODO: yield the full html instead
                    # return render(request, "index.html", {"invoices": invoices, "transports": transports})
                    yield SSE.patch_elements('<ul id="transport-list"></ul>')
                except queue.Empty:
                    yield ": keepalive\n\n"
        finally:
            bus.unsubscribe_global(q)

    return StreamingHttpResponse(stream(), content_type="text/event-stream")
