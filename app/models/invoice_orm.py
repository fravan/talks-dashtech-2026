from django.db import models


class InvoiceORM(models.Model):
    uid = models.TextField(primary_key=True)
    document_number = models.TextField()

    class Meta:
        db_table = "invoices"
