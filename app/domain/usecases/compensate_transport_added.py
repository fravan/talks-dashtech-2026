from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.invoice_repository import InvoiceNotFoundError, SaveError
from app.domain.repositories.django_invoices_repository import (
    EventSourcedInvoiceRepository,
    StateBasedInvoiceRepository,
)

CompensateTransportAddedErrors = InvoiceNotFoundError | SaveError


class CompensateTransportAddedUseCase:
    """
    Admin-only: correct a TransportAdded that should not have happened.

    Bypasses all business rules intentionally — this is a compensation, not a
    normal user action. The state-based side silently fixes the state; the
    event-sourced side records an explicit TransportAddedCompensated event so
    the correction (and its reason) are permanently visible in the event log.
    """

    def execute(
        self, invoice_uid: str, transport_uid: str, reason: str
    ) -> Result[None, CompensateTransportAddedErrors]:
        match StateBasedInvoiceRepository().get(invoice_uid):
            case Err(InvoiceNotFoundError()):
                return Err(InvoiceNotFoundError())
            case Ok(invoice):
                pass

        invoice.transport_uids.discard(transport_uid)

        match StateBasedInvoiceRepository().save(invoice):
            case Err(error):
                return Err(error)

        match EventSourcedInvoiceRepository().get(invoice_uid):
            case Err(InvoiceNotFoundError()):
                return Err(InvoiceNotFoundError())
            case Ok(es_invoice):
                pass

        es_invoice.compensate_transport_added(transport_uid, reason)

        match EventSourcedInvoiceRepository().save(es_invoice):
            case Err(error):
                return Err(error)

        return Ok(None)
