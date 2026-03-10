from abc import abstractmethod

from app.domain.entities.base import Result
from app.domain.entities.invoice import Invoice


class InvoiceNotFoundError:
    pass


class SaveError:
    pass


class InvoiceRepository[T: Invoice]:
    @abstractmethod
    def create(self, uid: str, document_number: str) -> T: ...

    @abstractmethod
    def get(self, uid: str) -> Result[T, InvoiceNotFoundError]: ...

    @abstractmethod
    def get_by_transport_uid(self, transport_uid: str) -> Result[T, InvoiceNotFoundError]: ...

    @abstractmethod
    def save(self, invoice: T) -> Result[None, SaveError]: ...
