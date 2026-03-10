from django.db import models


class TransportORM(models.Model):
    objects: models.Manager["TransportORM"]

    uid = models.TextField(primary_key=True)
    invoice_number = models.TextField(null=True, default=None)

    class Meta:
        db_table = "transports"
