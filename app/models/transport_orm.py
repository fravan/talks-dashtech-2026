from django.db import models


class TransportORM(models.Model):
    objects: models.Manager["TransportORM"]

    uid = models.TextField(primary_key=True)

    class Meta:
        db_table = "transports"
