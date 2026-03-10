from app.domain.entities.base import Result
from app.domain.entities.transport import Transport
from app.domain.entities.transport_repository import SaveError, TransportRepository


class CreateTransportUseCase:
    def __init__(self, transport_repo: TransportRepository):
        self.repo = transport_repo

    def execute(self, transport_id: str) -> Result[None, SaveError]:
        transport = Transport.create(transport_id)
        return self.repo.save(transport)
