from django.db import models


class CounterORM(models.Model):
    uid = models.TextField(primary_key=True)
    current_count = models.IntegerField(default=0)

    class Meta:
        db_table = 'counter'
