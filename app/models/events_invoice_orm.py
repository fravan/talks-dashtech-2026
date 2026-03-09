from django.db import models


class EventSourcedInvoiceORM(models.Model):
    uid = models.TextField(primary_key=True)
    version = models.IntegerField()
    event_type = models.TextField()
    event_data = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "invoice_events"
