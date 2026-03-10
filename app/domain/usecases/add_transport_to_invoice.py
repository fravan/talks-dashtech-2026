from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.invoice import Invoice
from app.domain.entities.invoice_repository import InvoiceNotFoundError, InvoiceRepository
from app.domain.entities.invoice_repository import SaveError as InvoiceSaveError
from app.domain.entities.transport import Transport
from app.domain.entities.transport_repository import SaveError as TransportSaveError
from app.domain.entities.transport_repository import TransportNotFoundError, TransportRepository
from app.domain.usecases.remove_transport_from_invoice import (
    TransportLinkedToFinalizedInvoiceError,
)


class InvoiceFinalizedError:
    pass


AddTransportToInvoiceErrors = (
    InvoiceNotFoundError
    | TransportNotFoundError
    | InvoiceSaveError
    | TransportSaveError
    | TransportLinkedToFinalizedInvoiceError
    | InvoiceFinalizedError
)


class AddTransportToInvoiceUseCase[T: Invoice]:
    def __init__(self, invoice_repo: InvoiceRepository[T], transport_repo: TransportRepository):
        self.invoice_repo = invoice_repo
        self.transport_repo = transport_repo

    def execute(
        self, invoice_uid: str, transport_uid: str
    ) -> Result[None, AddTransportToInvoiceErrors]:
        invoice_result = self.invoice_repo.get(invoice_uid)
        match invoice_result:
            case Err(InvoiceNotFoundError()):
                return Err(InvoiceNotFoundError())
            case Ok(invoice):
                pass

        transport_result = self.transport_repo.get(transport_uid)
        match transport_result:
            case Err(TransportNotFoundError()):
                return Err(TransportNotFoundError())
            case Ok(transport):
                pass

        match self._handle_previous_invoice(transport, invoice):
            case Err(_) as e:
                return e

        if not invoice.add_transport(transport.uid):
            return Err(InvoiceFinalizedError())
        transport.set_invoice_number(invoice.get_invoice_number())

        match self.invoice_repo.save(invoice):
            case Err(error):
                return Err(error)

        match self.transport_repo.save(transport):
            case Err(error):
                return Err(error)

        return Ok(None)

    def _handle_previous_invoice(self, transport: Transport, invoice: T):
        if transport.invoice_number is None:
            return Ok(None)
        # This is because we use 2 aggregates side by side
        if transport.invoice_number == invoice.get_invoice_number():
            return Ok(None)

        previous_invoice_result = self.invoice_repo.get_by_transport_uid(transport.uid)
        match previous_invoice_result:
            case Ok(previous_invoice):
                if previous_invoice.uid != invoice.uid:
                    res = previous_invoice.remove_transport(
                        transport.uid, f"transferred to {invoice.get_invoice_number()}"
                    )
                    if not res:
                        return Err(
                            TransportLinkedToFinalizedInvoiceError(
                                invoice_uid=previous_invoice.uid
                            )
                        )
                    match self.invoice_repo.save(previous_invoice):
                        case Err(_):
                            return Err(InvoiceSaveError())
