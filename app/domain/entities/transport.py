from app.domain.entities.base import DashdocBaseModel


class Transport(DashdocBaseModel):
    uid: str
    invoice_number: str | None

    @staticmethod
    def create(uid: str) -> "Transport":
        return Transport(uid=uid, invoice_number=None)

    def set_invoice_number(self, invoice_number: str | None):
        self.invoice_number = invoice_number
