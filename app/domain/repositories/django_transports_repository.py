from django.db import IntegrityError

from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.transport import Transport
from app.domain.entities.transport_repository import (
    SaveError,
    TransportAlreadyExistsError,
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
        orm = self._to_orm(transport)
        if transport.last_known_saved_values is None:
            try:
                orm.save(force_insert=True)
                return Ok(None)
            except IntegrityError:
                return Err(TransportAlreadyExistsError())
        else:
            try:
                orm.save(force_update=True)
                return Ok(None)
            except IntegrityError:
                return Err(TransportNotFoundError())

    def _to_orm(self, transport: Transport) -> TransportORM:
        return TransportORM(
            uid=transport.uid,
            invoice_number=transport.invoice_number,
        )

    def _to_entity(self, orm: TransportORM) -> Transport:
        transport = Transport(
            uid=orm.uid,
            invoice_number=orm.invoice_number,
        )
        transport.set_known_saved_values_to_current()
        return transport
