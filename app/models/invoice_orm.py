from django.db import models


class InvoiceORM(models.Model):
    """State-based invoice: stores current state directly."""

    objects: models.Manager["InvoiceORM"]  # ty:ignore[invalid-type-arguments]

    uid: str = models.TextField(primary_key=True)  # ty:ignore[invalid-assignment]
    document_number: str = models.TextField(unique=True)  # ty:ignore[invalid-assignment]
    status: str = models.TextField(
        default="draft"
    )  # draft | finalized  # ty:ignore[invalid-assignment]

    class Meta:
        db_table = "invoices"
        ordering = ["document_number"]


class TransportInInvoiceORM(models.Model):
    """Explicit join table linking transports to a state-based invoice."""

    objects: models.Manager["TransportInInvoiceORM"]  # ty:ignore[invalid-type-arguments]

    invoice_uid = models.TextField(db_index=True)
    transport_uid = models.TextField(db_index=True)

    class Meta:
        db_table = "invoice_transports"
        constraints = [
            models.UniqueConstraint(
                fields=["invoice_uid", "transport_uid"], name="pk_invoice_transport"
            )
        ]


class InvoiceEventORM(models.Model):
    """Event-sourced invoice: stores the sequence of events."""

    objects: models.Manager["InvoiceEventORM"]  # ty:ignore[invalid-type-arguments]

    invoice_uid: str = models.TextField(db_index=True)  # ty:ignore[invalid-assignment]
    version: int = models.IntegerField()  # ty:ignore[invalid-assignment]
    event_type: str = models.TextField()  # ty:ignore[invalid-assignment]
    event_data = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "invoice_events"
        unique_together = [("invoice_uid", "version")]
        ordering = ["version"]


class ProjectedInvoiceORM(models.Model):
    """Read model derived by replaying the event log."""

    objects: models.Manager["ProjectedInvoiceORM"]  # ty:ignore[invalid-type-arguments]  # type: ignore[type-arg]

    uid = models.TextField(primary_key=True)
    document_number = models.TextField()
    status = models.TextField(default="draft")
    transport_uids = models.JSONField(default=list)
    version: int = models.IntegerField()  # ty:ignore[invalid-assignment]

    class Meta:
        db_table = "invoice_projections"
        ordering = ["document_number"]
