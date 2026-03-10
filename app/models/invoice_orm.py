from django.db import models


class InvoiceORM(models.Model):
    """State-based invoice: stores current state directly."""

    objects: models.Manager["InvoiceORM"]  # ty:ignore[invalid-type-arguments]

    uid = models.TextField(primary_key=True)
    document_number = models.TextField(unique=True)
    status = models.TextField(default="draft")  # draft | finalized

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
            models.UniqueConstraint(fields=["invoice_uid", "transport_uid"], name="pk_invoice_transport")
        ]


class InvoiceEventORM(models.Model):
    """Event-sourced invoice: stores the sequence of events."""

    objects: models.Manager["InvoiceEventORM"]  # ty:ignore[invalid-type-arguments]

    invoice_uid = models.TextField(db_index=True)
    version = models.IntegerField()
    event_type = models.TextField()
    event_data = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "invoice_events"
        unique_together = [("invoice_uid", "version")]
        ordering = ["version"]
