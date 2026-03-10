from abc import abstractmethod
from typing import Literal, assert_never

from pydantic import Field

from app.domain.entities.base import (
    DashdocBaseModel,
    DashdocFrozenBaseModel,
    EventSourcedAggregate,
)

InvoiceStatus = Literal["draft", "finalized"]


class Invoice:
    uid: str

    @abstractmethod
    def get_invoice_number(self) -> str: ...

    @abstractmethod
    def finalize(self) -> None: ...

    @abstractmethod
    def add_transport(self, transport_uid: str) -> bool: ...

    @abstractmethod
    def remove_transport(self, transport_uid: str, reason: str) -> bool: ...


# ---------------------------------------------------------------------------
# Events (used by EventSourcedInvoice)
# ---------------------------------------------------------------------------


class InvoiceCreated(DashdocFrozenBaseModel):
    invoice_uid: str
    document_number: str


class TransportAdded(DashdocFrozenBaseModel):
    transport_uid: str


class TransportRemoved(DashdocFrozenBaseModel):
    transport_uid: str
    reason: str = "user action"


class TransportAddedCompensated(DashdocFrozenBaseModel):
    transport_uid: str
    reason: str


class InvoiceFinalized(DashdocFrozenBaseModel):
    pass


InvoiceEvent = (
    InvoiceCreated
    | TransportAdded
    | TransportRemoved
    | TransportAddedCompensated
    | InvoiceFinalized
)


# ---------------------------------------------------------------------------
# State-based aggregate
# ---------------------------------------------------------------------------


class StateBasedInvoice(DashdocBaseModel, Invoice):
    uid: str
    document_number: str
    status: InvoiceStatus = "draft"
    transport_uids: set[str] = Field(default_factory=set)

    @staticmethod
    def create(uid: str, document_number: str) -> "StateBasedInvoice":
        return StateBasedInvoice(
            uid=uid,
            document_number=document_number,
            status="draft",
            transport_uids=set(),
        )

    def get_invoice_number(self) -> str:
        return self.document_number

    def finalize(self) -> None:
        if self.status == "draft":
            self.status = "finalized"

    def add_transport(self, transport_uid: str) -> bool:
        self.transport_uids.add(transport_uid)
        return True

    def remove_transport(self, transport_uid: str, reason: str) -> bool:
        if self.status == "finalized":
            return False
        self.transport_uids.discard(transport_uid)
        return True


# ---------------------------------------------------------------------------
# Event-sourced aggregate
# ---------------------------------------------------------------------------


class EventSourcedInvoice(EventSourcedAggregate, Invoice):
    uid: str = ""
    document_number: str = ""
    status: InvoiceStatus = "draft"
    transport_uids: set[str] = Field(default_factory=set)

    @staticmethod
    def create(uid: str, document_number: str) -> "EventSourcedInvoice":
        invoice = EventSourcedInvoice()
        invoice.record(InvoiceCreated(invoice_uid=uid, document_number=document_number))
        return invoice

    # --- commands ---

    def add_transport(self, transport_uid: str) -> bool:
        if transport_uid not in self.transport_uids:
            self.record(TransportAdded(transport_uid=transport_uid))
        return True

    def remove_transport(self, transport_uid: str, reason: str) -> bool:
        if self.status == "finalized":
            return False
        if transport_uid in self.transport_uids:
            self.record(TransportRemoved(transport_uid=transport_uid, reason=reason))
        return True

    def compensate_transport_added(self, transport_uid: str, reason: str) -> None:
        """Admin-only: correct a mistaken TransportAdded without business rule checks."""
        if transport_uid in self.transport_uids:
            self.record(TransportAddedCompensated(transport_uid=transport_uid, reason=reason))

    def get_invoice_number(self) -> str:
        return self.document_number

    def finalize(self) -> None:
        if self.status == "draft":
            self.record(InvoiceFinalized())

    # --- apply (projection logic) ---

    def _apply(self, event: InvoiceEvent) -> None:
        match event:
            case InvoiceCreated():
                self.uid = event.invoice_uid
                self.document_number = event.document_number
            case TransportAdded():
                self.transport_uids.add(event.transport_uid)
            case TransportRemoved():
                self.transport_uids.discard(event.transport_uid)
            case TransportAddedCompensated():
                self.transport_uids.discard(event.transport_uid)
            case InvoiceFinalized():
                self.status = "finalized"
            case _ as unreachable:
                assert_never(unreachable)
