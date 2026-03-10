import json
from uuid import uuid4

from django.http import HttpResponse
from app.controllers.base import ActionView
from app.controllers.share import merge_toast_error, sse_response

from app.bus import bus
from app.domain.entities.base import Err
from app.domain.repositories.django_invoices_repository import (
    EventSourcedInvoiceRepository,
    StateBasedInvoiceRepository,
)
from app.domain.usecases.create_invoice import CreateInvoiceUseCase


class InvoicesController(ActionView):
    def post(self, request):
        payload = json.loads(request.body)

        uid = str(uuid4())
        document_number = payload.get("document_number", "INV-001")

        match CreateInvoiceUseCase(StateBasedInvoiceRepository()).execute(
            uid=uid, document_number=document_number
        ):
            case Err(_):
                return sse_response(merge_toast_error("Failed to create invoice"))

        match CreateInvoiceUseCase(EventSourcedInvoiceRepository()).execute(
            uid=uid, document_number=document_number
        ):
            case Err(_):
                return sse_response(merge_toast_error("Failed to create invoice"))

        bus.publish_global()
        return HttpResponse(status=204)
