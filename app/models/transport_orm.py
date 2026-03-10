from django.db import models


class TransportORM(models.Model):
    objects: models.Manager["TransportORM"]

    uid: str = models.TextField(primary_key=True)  # ty:ignore[invalid-assignment]
    invoice_number: str | None = models.TextField(null=True, default=None)  # ty:ignore[invalid-assignment]

    class Meta:
        db_table = "transports"
        ordering = ["uid"]
