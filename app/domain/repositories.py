"""
Repository implementations for both aggregate types.
"""

import uuid

from app.models.invoice_orm import InvoiceEventORM, InvoiceORM, TransportInInvoiceORM
from app.models.transport_orm import TransportORM

from .invoice import (
    EventSourcedInvoice,
    InvoiceCreated,
    InvoiceEvent,
    InvoiceFinalized,
    StateBasedInvoice,
    TransportAdded,
    TransportRemoved,
)

# ---------------------------------------------------------------------------
# Transport repository
# ---------------------------------------------------------------------------


class TransportRepository:
    def list_all(self) -> list[str]:
        return list(TransportORM.objects.values_list("uid", flat=True))

    def create(self) -> str:
        uid = f"T-{str(uuid.uuid4())[:8].upper()}"
        TransportORM.objects.create(uid=uid)
        return uid


# ---------------------------------------------------------------------------
# State-based repository
# ---------------------------------------------------------------------------


class StateBasedInvoiceRepository:
    def list_all(self) -> list[StateBasedInvoice]:
        return [self.get(orm.uid) for orm in InvoiceORM.objects.all()]

    def get(self, uid: str) -> StateBasedInvoice:
        orm = InvoiceORM.objects.get(uid=uid)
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
        return entity

    def save(self, invoice: StateBasedInvoice) -> None:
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


# ---------------------------------------------------------------------------
# Event-sourced repository
# ---------------------------------------------------------------------------

_EVENT_TYPE_MAP = {
    "InvoiceCreated": InvoiceCreated,
    "TransportAdded": TransportAdded,
    "TransportRemoved": TransportRemoved,
    "InvoiceFinalized": InvoiceFinalized,
}


def _serialize(event: InvoiceEvent) -> tuple[str, dict]:
    return type(event).__name__, event.__dict__


def _deserialize(event_type: str, event_data: dict) -> InvoiceEvent:
    cls = _EVENT_TYPE_MAP[event_type]
    return cls(**event_data)


class EventSourcedInvoiceRepository:
    def get(self, uid: str) -> EventSourcedInvoice:
        orm_events = InvoiceEventORM.objects.filter(invoice_uid=uid)
        events = [_deserialize(e.event_type, e.event_data) for e in orm_events]
        entity = EventSourcedInvoice.reconstitute(events, uid=uid, document_number="")
        entity.set_known_saved_values_to_current()
        return entity

    def save(self, invoice: EventSourcedInvoice) -> None:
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

    def get_events(self, uid: str) -> list[InvoiceEventORM]:
        return list(InvoiceEventORM.objects.filter(invoice_uid=uid))
