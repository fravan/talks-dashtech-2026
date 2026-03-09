from typing import Literal, assert_never

from pydantic import Field

from app.domain.base import DashdocBaseModel, DashdocFrozenBaseModel, EventSourcedAggregate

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


class EventSourcedInvoice(EventSourcedAggregate):
    uid: str
    document_number: str
    status: InvoiceStatus = "draft"
    transport_uids: set[str] = Field(default_factory=set)

    # --- commands ---

    def add_transport(self, transport_uid: str) -> None:
        # FIXME: We should not allow to add a transport on a finalized invoice
        self._record(TransportAdded(invoice_uid=self.uid, transport_uid=transport_uid))

    def remove_transport(self, transport_uid: str) -> None:
        if transport_uid in self.transport_uids:
            self._record(TransportRemoved(invoice_uid=self.uid, transport_uid=transport_uid))

    def finalize(self) -> None:
        if self.status == "draft":
            self._record(InvoiceFinalized(invoice_uid=self.uid))

    # --- apply (projection logic) ---

    def _apply(self, event: InvoiceEvent) -> None:
        match event:
            case InvoiceCreated():
                self.document_number = event.document_number
            case TransportAdded():
                self.transport_uids.add(event.transport_uid)
            case TransportRemoved():
                self.transport_uids.discard(event.transport_uid)
            case InvoiceFinalized():
                self.status = "finalized"
            case _ as unreachable:
                assert_never(unreachable)
