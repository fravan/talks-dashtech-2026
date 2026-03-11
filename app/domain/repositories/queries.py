from app.domain.entities.invoice import EventSourcedInvoice
from app.domain.repositories.django_invoices_repository import _deserialize
from app.models.invoice_orm import (
    InvoiceEventORM,
    InvoiceORM,
    ProjectedInvoiceORM,
    TransportInInvoiceORM,
)
from app.models.transport_orm import TransportORM


class DjangoORMQueries:
    def query_all_transports(self) -> list[TransportORM]:
        return TransportORM.objects.all()

    def get_invoice_state(self, uid: str) -> tuple[InvoiceORM, list[TransportInInvoiceORM]]:
        invoice = InvoiceORM.objects.get(uid=uid)
        transports = TransportInInvoiceORM.objects.filter(invoice_uid=uid).all()
        return (invoice, transports)

    def query_all_invoices(self) -> list[ProjectedInvoiceORM]:
        return ProjectedInvoiceORM.objects.all()

    def get_invoice_events(self, uid: str) -> list[InvoiceEventORM]:
        return InvoiceEventORM.objects.filter(invoice_uid=uid).all()

    def get_invoice_projection(self, uid: str) -> ProjectedInvoiceORM:
        return ProjectedInvoiceORM.objects.get(uid=uid)

    def get_projection_at_version(
        self, uid: str, version: int
    ) -> tuple[ProjectedInvoiceORM | None, int]:
        orm_events = InvoiceEventORM.objects.filter(invoice_uid=uid).all()
        if not orm_events.exists():
            return (None, 0)

        max_version = max(orm_events, key=lambda x: x.version).version or 0
        orm_events = (
            orm_events
            if version == -1
            else [event for event in orm_events if event.version <= version]
        )
        events = [_deserialize(e.event_type, e.event_data) for e in orm_events]
        aggregate = EventSourcedInvoice.reconstitute(events)
        return (
            ProjectedInvoiceORM(
                uid=uid,
                document_number=aggregate.document_number,
                status=aggregate.status,
                transport_uids=sorted(aggregate.transport_uids),
                version=version,
            ),
            max_version,
        )
