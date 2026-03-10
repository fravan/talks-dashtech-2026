from app.domain.entities.base import Result
from app.domain.entities.invoice import Invoice
from app.domain.entities.invoice_repository import InvoiceRepository, SaveError


class CreateInvoiceUseCase[T: Invoice]:
    def __init__(self, invoice_repo: InvoiceRepository[T]):
        self.repo = invoice_repo

    def execute(self, uid: str, document_number: str) -> Result[None, SaveError]:
        invoice = self.repo.create(uid, document_number)
        return self.repo.save(invoice)
