import json

from django.db import transaction
from django.http import HttpResponse

from app.bus import bus
from app.controllers.base import ActionView
from app.controllers.share import err_response
from app.domain.entities.base import Err
from app.domain.entities.transport_repository import TransportAlreadyExistsError
from app.domain.repositories.django_transports_repository import DjangoTransportRepository
from app.domain.usecases.create_transport import CreateTransportUseCase


class TransportsController(ActionView):
    @transaction.atomic
    def post(self, request):
        payload = json.loads(request.body)
        transport_uid = payload.get("transport_uid", "T-001")
        match CreateTransportUseCase(DjangoTransportRepository()).execute(transport_uid):
            case Err(TransportAlreadyExistsError()):
                return err_response("Transport already exists")
            case Err(_):
                return err_response("An error occurred")

        transaction.on_commit(lambda: bus.publish_global())
        return HttpResponse(status=204)
