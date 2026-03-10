from django.db import IntegrityError

from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.transport import Transport
from app.domain.entities.transport_repository import (
    SaveError,
    TransportNotFoundError,
    TransportRepository,
)
from app.models.transport_orm import TransportORM


class DjangoTransportRepository(TransportRepository):
    def query_all_db(self) -> list[TransportORM]:
        return TransportORM.objects.all()

    def get(self, uid: str) -> Result[Transport, TransportNotFoundError]:
        orm = TransportORM.objects.filter(uid=uid).first()
        if orm is None:
            return Err(TransportNotFoundError())

        transport = Transport(
            uid=orm.uid,
            invoice_number=None,
        )
        return Ok(transport)

    def save(self, transport: Transport) -> Result[None, SaveError]:
        try:
            TransportORM.objects.update_or_create(
                uid=transport.uid,
            )
            return Ok(None)
        except IntegrityError:
            return Err(SaveError())
