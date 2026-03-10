from abc import abstractmethod

from app.domain.entities.base import Result


class InvoiceNotFoundError:
    pass


class SaveError:
    pass


class InvoiceRepository[T]:
    @abstractmethod
    def get(self, uid: str) -> Result[T, InvoiceNotFoundError]: ...

    @abstractmethod
    def save(self, invoice: T) -> Result[None, SaveError]: ...
