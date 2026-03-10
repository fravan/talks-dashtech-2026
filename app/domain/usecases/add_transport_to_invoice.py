from typing import Generic

from app.domain.entities.base import Err, Ok, Result, is_err
from app.domain.entities.invoice_repository import InvoiceNotFoundError, InvoiceRepository, T
from app.domain.entities.invoice_repository import SaveError as InvoiceSaveError
from app.domain.entities.transport_repository import SaveError as TransportSaveError
from app.domain.entities.transport_repository import TransportNotFoundError, TransportRepository

AddTransportToInvoiceErrors = (
    InvoiceNotFoundError | TransportNotFoundError | InvoiceSaveError | TransportSaveError
)


class AddTransportToInvoiceUseCase(Generic[T]):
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

        invoice.add_transport(transport.uid)
        transport.set_invoice_number(invoice.get_document_number())

        save_err = self.invoice_repo.save(invoice)
        if is_err(save_err):
            return save_err

        return self.transport_repo.save(transport)
