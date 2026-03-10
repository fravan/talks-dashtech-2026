import queue

from datastar_py import ServerSentEventGenerator as SSE
from django.http import StreamingHttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from app.bus import bus
from app.controllers.base import ActionView, action
from app.domain.repositories.django_invoices_repository import (
    EventSourcedInvoiceRepository,
    StateBasedInvoiceRepository,
)
from app.domain.repositories.django_transports_repository import DjangoTransportRepository

state_repo = StateBasedInvoiceRepository()
event_repo = EventSourcedInvoiceRepository()
transport_repo = DjangoTransportRepository()


class IndexController(ActionView):
    def get(self, request):
        invoices = state_repo.query_all_db()
        transports = transport_repo.query_all_db()
        return render(request, "index.html", {"invoices": invoices, "transports": transports})

    @action(method="get", route="updates")
    def updates(self, request):
        def stream():
            q = bus.subscribe_global()
            try:
                while True:
                    try:
                        q.get(timeout=15)
                        invoices = state_repo.query_all_db()
                        transports = transport_repo.query_all_db()
                        html = render_to_string(
                            "index.html", {"invoices": invoices, "transports": transports}
                        )
                        yield SSE.patch_elements(html)
                    except queue.Empty:
                        yield ": keepalive\n\n"
            finally:
                bus.unsubscribe_global(q)

        return StreamingHttpResponse(stream(), content_type="text/event-stream")
