from django.core.management.base import BaseCommand

from app.domain.repositories.django_invoices_repository import (
    EventSourcedInvoiceRepository,
    StateBasedInvoiceRepository,
)
from app.domain.repositories.django_transports_repository import DjangoTransportRepository
from app.domain.usecases.add_transport_to_invoice import AddTransportToInvoiceUseCase
from app.domain.usecases.create_invoice import CreateInvoiceUseCase
from app.domain.usecases.create_transport import CreateTransportUseCase

TRANSPORTS = ["T-001", "T-002", "T-003", "T-004", "T-005"]

INVOICES = [
    {"uid": "INV-A", "document_number": "2025-001"},
    {"uid": "INV-B", "document_number": "2025-002"},
    {"uid": "INV-C", "document_number": "2025-003"},
]


class Command(BaseCommand):
    help = "Seed the database with sample transports and invoices"

    def handle(self, *args, **kwargs):
        transport_repo = DjangoTransportRepository()

        for uid in TRANSPORTS:
            CreateTransportUseCase(transport_repo).execute(uid)
            self.stdout.write(f"  transport {uid}")

        for inv in INVOICES:
            CreateInvoiceUseCase(StateBasedInvoiceRepository()).execute(
                inv["uid"], inv["document_number"]
            )
            CreateInvoiceUseCase(EventSourcedInvoiceRepository()).execute(
                inv["uid"], inv["document_number"]
            )
            self.stdout.write(f"  invoice {inv['uid']} ({inv['document_number']})")

        # Add a few transports to INV-A to make it interesting
        for transport_uid in ["T-001", "T-002", "T-003"]:
            AddTransportToInvoiceUseCase(StateBasedInvoiceRepository(), transport_repo).execute(
                "INV-A", transport_uid
            )
            AddTransportToInvoiceUseCase(EventSourcedInvoiceRepository(), transport_repo).execute(
                "INV-A", transport_uid
            )
            self.stdout.write(f"  added {transport_uid} to INV-A")

        self.stdout.write(self.style.SUCCESS("Seed complete."))
