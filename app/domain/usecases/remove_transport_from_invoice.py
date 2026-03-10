from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.invoice import Invoice
from app.domain.entities.invoice_repository import InvoiceNotFoundError, InvoiceRepository
from app.domain.entities.invoice_repository import SaveError as InvoiceSaveError
from app.domain.entities.transport_repository import SaveError as TransportSaveError
from app.domain.entities.transport_repository import TransportNotFoundError, TransportRepository

RemoveTransportFromInvoiceErrors = (
    InvoiceNotFoundError | TransportNotFoundError | InvoiceSaveError | TransportSaveError
)


class RemoveTransportFromInvoiceUseCase[T: Invoice]:
    def __init__(self, invoice_repo: InvoiceRepository[T], transport_repo: TransportRepository):
        self.invoice_repo = invoice_repo
        self.transport_repo = transport_repo

    def execute(
        self, invoice_uid: str, transport_uid: str, reason: str = "user action"
    ) -> Result[None, RemoveTransportFromInvoiceErrors]:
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

        invoice.remove_transport(transport.uid, reason)
        transport.set_invoice_number(None)

        match self.invoice_repo.save(invoice):
            case Err(error):
                return Err(error)

        match self.transport_repo.save(transport):
            case Err(error):
                return Err(error)

        return Ok(None)
