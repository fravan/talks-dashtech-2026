from typing import Literal

from pydantic import Field, PrivateAttr

from app.domain.base import DashdocBaseModel, DashdocFrozenBaseModel

InvoiceStatus = Literal["draft", "finalized"]


# ---------------------------------------------------------------------------
# Events (used by EventSourcedInvoice)
# ---------------------------------------------------------------------------


class InvoiceCreated(DashdocFrozenBaseModel):
    invoice_uid: str
    document_number: str


class TransportAdded(DashdocFrozenBaseModel):
    invoice_uid: str
    transport_uid: str


class TransportRemoved(DashdocFrozenBaseModel):
    invoice_uid: str
    transport_uid: str


class InvoiceFinalized(DashdocFrozenBaseModel):
    invoice_uid: str


InvoiceEvent = InvoiceCreated | TransportAdded | TransportRemoved | InvoiceFinalized


# ---------------------------------------------------------------------------
# State-based aggregate
# ---------------------------------------------------------------------------


class StateBasedInvoice(DashdocBaseModel):
    uid: str
    document_number: str
    status: InvoiceStatus = "draft"
    transport_uids: set[str] = Field(default_factory=set)

    def finalize(self) -> None:
        if self.status == "draft":
            self.status = "finalized"

    def add_transport(self, transport_uid: str) -> None:
        # FIXME: We should not allow to add a transport on a finalized invoice
        self.transport_uids.add(transport_uid)

    def remove_transport(self, transport_uid: str) -> None:
        self.transport_uids.discard(transport_uid)


# ---------------------------------------------------------------------------
# Event-sourced aggregate
# ---------------------------------------------------------------------------


class EventSourcedInvoice(DashdocBaseModel):
    uid: str
    document_number: str
    status: InvoiceStatus = "draft"
    transport_uids: set[str] = Field(default_factory=set)
    _version: int = PrivateAttr(default=0)
    _pending_events: list[InvoiceEvent] = PrivateAttr(default_factory=list)

    # --- commands ---

    def add_transport(self, transport_uid: str) -> None:
        # FIXME: We should not allow to add a transport on a finalized invoice
        event = TransportAdded(invoice_uid=self.uid, transport_uid=transport_uid)
        self._apply(event)
        self._pending_events.append(event)

    def remove_transport(self, transport_uid: str) -> None:
        if transport_uid in self.transport_uids:
            event = TransportRemoved(invoice_uid=self.uid, transport_uid=transport_uid)
            self._apply(event)
            self._pending_events.append(event)

    def finalize(self) -> None:
        if self.status == "draft":
            event = InvoiceFinalized(invoice_uid=self.uid)
            self._apply(event)
            self._pending_events.append(event)

    # --- apply (projection logic) ---

    def _apply(self, event: InvoiceEvent) -> None:
        if isinstance(event, InvoiceCreated):
            self.document_number = event.document_number
        elif isinstance(event, TransportAdded):
            self.transport_uids.add(event.transport_uid)
        elif isinstance(event, TransportRemoved):
            self.transport_uids.discard(event.transport_uid)
        elif isinstance(event, InvoiceFinalized):
            self.status = "finalized"
        self._version += 1

    # --- reconstitution ---

    @classmethod
    def reconstitute(cls, uid: str, events: list[InvoiceEvent]) -> "EventSourcedInvoice":
        invoice = cls(uid=uid, document_number="")
        invoice._version = 0
        invoice._pending_events = []
        for event in events:
            invoice._apply(event)
        return invoice
