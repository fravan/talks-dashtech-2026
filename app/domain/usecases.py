from uuid import uuid4

from app.domain.invoice import EventSourcedInvoice, StateBasedInvoice
from app.domain.repositories import EventSourcedInvoiceRepository, StateBasedInvoiceRepository


class CreateInvoiceUseCase:
    def execute(self, document_number: str) -> str:
        uid = str(uuid4())
        state_based = StateBasedInvoice.create(uid, document_number)
        event_sourced = EventSourcedInvoice.create(uid, document_number)

        StateBasedInvoiceRepository().save(state_based)
        EventSourcedInvoiceRepository().save(event_sourced)

        return uid
