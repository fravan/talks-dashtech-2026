from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.invoice import Invoice
from app.domain.entities.invoice_repository import (
    InvoiceNotFoundError,
    InvoiceRepository,
    SaveError,
)

FinalizeInvoiceErrors = InvoiceNotFoundError | SaveError


class FinalizeInvoiceUseCase[T: Invoice]:
    def __init__(self, invoice_repo: InvoiceRepository[T]):
        self.invoice_repo = invoice_repo

    def execute(self, invoice_uid: str) -> Result[None, FinalizeInvoiceErrors]:
        invoice_result = self.invoice_repo.get(invoice_uid)
        match invoice_result:
            case Err(InvoiceNotFoundError()):
                return Err(InvoiceNotFoundError())
            case Ok(invoice):
                pass

        invoice.finalize()

        match self.invoice_repo.save(invoice):
            case Err(error):
                return Err(error)

        return Ok(None)
