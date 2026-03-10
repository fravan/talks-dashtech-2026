from uuid import uuid4

from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.invoice import EventSourcedInvoice, StateBasedInvoice
from app.domain.entities.invoice_repository import InvoiceRepository
from app.domain.repositories.django_invoices_repository import (
    EventSourcedInvoiceRepository,
    StateBasedInvoiceRepository,
)


class CreateInvoiceUseCase[T]:
    def __init__(self, invoice_repo: InvoiceRepository[T]):
        self.repo = invoice_repo

    def execute(self, document_number: str) -> Result[str, None]:
        uid = str(uuid4())
        state_based = StateBasedInvoice.create(uid, document_number)
        event_sourced = EventSourcedInvoice.create(uid, document_number)

        err = StateBasedInvoiceRepository().save(state_based)
        if err.is_err():
            return Err(None)

        err = EventSourcedInvoiceRepository().save(event_sourced)
        if err.is_err():
            return Err(None)

        return Ok(uid)
