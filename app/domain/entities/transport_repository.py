from abc import abstractmethod

from app.domain.entities.base import Result
from app.domain.entities.transport import Transport


class TransportNotFoundError:
    pass


class TransportAlreadyExistsError:
    pass


SaveError = TransportNotFoundError | TransportAlreadyExistsError


class TransportRepository:
    @abstractmethod
    def get(self, uid: str) -> Result[Transport, TransportNotFoundError]: ...

    @abstractmethod
    def save(self, transport: Transport) -> Result[None, SaveError]: ...
