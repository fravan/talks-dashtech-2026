"""
Repository implementations for both aggregate types.
"""

from django.db import IntegrityError

from app.domain.entities.base import Err, Ok, Result
from app.domain.entities.invoice import (
    EventSourcedInvoice,
    InvoiceCreated,
    InvoiceEvent,
    InvoiceFinalized,
    StateBasedInvoice,
    TransportAdded,
    TransportAddedCompensated,
    TransportRemoved,
)
from app.domain.entities.invoice_repository import (
    InvoiceNotFoundError,
    InvoiceRepository,
    SaveError,
)
from app.models.invoice_orm import (
    InvoiceEventORM,
    InvoiceORM,
    ProjectedInvoiceORM,
    TransportInInvoiceORM,
)

# ---------------------------------------------------------------------------
# State-based repository
# ---------------------------------------------------------------------------


class StateBasedInvoiceRepository(InvoiceRepository[StateBasedInvoice]):
    def create(self, uid: str, document_number: str) -> StateBasedInvoice:
        return StateBasedInvoice.create(uid, document_number)

    def get(self, uid: str) -> Result[StateBasedInvoice, InvoiceNotFoundError]:
        orm = InvoiceORM.objects.filter(uid=uid).first()
        if orm is None:
            return Err(InvoiceNotFoundError())

        transport_uids = list(
            TransportInInvoiceORM.objects.filter(invoice_uid=uid).values_list(
                "transport_uid", flat=True
            )
        )
        entity = StateBasedInvoice(
            uid=orm.uid,
            document_number=orm.document_number,
            status=orm.status,
            transport_uids=set(transport_uids),
        )
        entity.set_known_saved_values_to_current()
        return Ok(entity)

    def get_by_transport_uid(
        self, transport_uid: str
    ) -> Result[StateBasedInvoice, InvoiceNotFoundError]:
        transport_in_invoice = TransportInInvoiceORM.objects.filter(
            transport_uid=transport_uid
        ).first()
        if transport_in_invoice is None:
            return Err(InvoiceNotFoundError())
        return self.get(transport_in_invoice.invoice_uid)

    def save(self, invoice: StateBasedInvoice) -> Result[None, SaveError]:
        try:
            InvoiceORM.objects.update_or_create(
                uid=invoice.uid,
                defaults={
                    "document_number": invoice.document_number,
                    "status": invoice.status,
                },
            )
            previous = invoice.last_known_saved_values
            previous_uids = previous.transport_uids if previous is not None else set()
            added = invoice.transport_uids - previous_uids
            removed = previous_uids - invoice.transport_uids
            for transport_uid in added:
                TransportInInvoiceORM.objects.create(
                    invoice_uid=invoice.uid, transport_uid=transport_uid
                )
            if removed:
                TransportInInvoiceORM.objects.filter(
                    invoice_uid=invoice.uid, transport_uid__in=removed
                ).delete()
            return Ok(None)
        except IntegrityError:
            return Err(SaveError())


# ---------------------------------------------------------------------------
# Event-sourced repository
# ---------------------------------------------------------------------------

_EVENT_TYPE_MAP = {
    "InvoiceCreated": InvoiceCreated,
    "TransportAdded": TransportAdded,
    "TransportRemoved": TransportRemoved,
    "TransportAddedCompensated": TransportAddedCompensated,
    "InvoiceFinalized": InvoiceFinalized,
}


def _serialize(event: InvoiceEvent) -> tuple[str, dict]:
    return type(event).__name__, event.__dict__


def _deserialize(event_type: str, event_data: dict) -> InvoiceEvent:
    cls = _EVENT_TYPE_MAP[event_type]
    return cls(**event_data)


class EventSourcedInvoiceRepository(InvoiceRepository[EventSourcedInvoice]):
    def create(self, uid: str, document_number: str) -> EventSourcedInvoice:
        return EventSourcedInvoice.create(uid, document_number)

    def get(self, uid: str) -> Result[EventSourcedInvoice, InvoiceNotFoundError]:
        orm_events = InvoiceEventORM.objects.filter(invoice_uid=uid)
        if len(orm_events) == 0:
            return Err(InvoiceNotFoundError())

        events = [_deserialize(e.event_type, e.event_data) for e in orm_events]
        entity = EventSourcedInvoice.reconstitute(events)
        entity.set_known_saved_values_to_current()
        return Ok(entity)

    def get_by_transport_uid(
        self, transport_uid: str
    ) -> Result[EventSourcedInvoice, InvoiceNotFoundError]:
        projection = ProjectedInvoiceORM.objects.filter(
            transport_uids__contains=[transport_uid]
        ).first()
        if projection is None:
            return Err(InvoiceNotFoundError())
        return self.get(projection.uid)

    def save(self, invoice: EventSourcedInvoice) -> Result[None, SaveError]:
        try:
            version = invoice._version - len(invoice._pending_events)
            for event in invoice._pending_events:
                event_type, event_data = _serialize(event)
                InvoiceEventORM.objects.create(
                    invoice_uid=invoice.uid,
                    version=version,
                    event_type=event_type,
                    event_data=event_data,
                )
                version += 1
            invoice._pending_events.clear()
            ProjectedInvoiceORM.objects.update_or_create(
                uid=invoice.uid,
                defaults={
                    "document_number": invoice.document_number,
                    "status": invoice.status,
                    "transport_uids": sorted(invoice.transport_uids),
                    "version": invoice._version - 1,
                },
            )
            return Ok(None)
        except IntegrityError:
            return Err(SaveError())
