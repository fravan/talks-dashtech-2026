from app.domain.entities.base import DashdocBaseModel


class Transport(DashdocBaseModel):
    uid: str

    @staticmethod
    def create(uid: str) -> "Transport":
        return Transport(uid=uid)
