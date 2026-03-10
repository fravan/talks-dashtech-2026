from abc import abstractmethod
from typing import TypeVar

from app.domain.entities.base import Result
from app.domain.entities.invoice import Invoice


class InvoiceNotFoundError:
    pass


class SaveError:
    pass


T = TypeVar("T", bound=Invoice)


class InvoiceRepository[T: Invoice]:
    @abstractmethod
    def get(self, uid: str) -> Result[T, InvoiceNotFoundError]: ...

    @abstractmethod
    def save(self, invoice: T) -> Result[None, SaveError]: ...
