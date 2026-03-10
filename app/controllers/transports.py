import json

from django.http import HttpResponse
from app.controllers.base import ActionView

from app.bus import bus
from app.domain.entities.base import Err, Ok
from app.domain.repositories.django_transports_repository import DjangoTransportRepository
from app.domain.usecases.create_transport import CreateTransportUseCase


class TransportsController(ActionView):
    def post(self, request):
        payload = json.loads(request.body)
        transport_uid = payload.get("transport_uid", "T-001")
        match CreateTransportUseCase(DjangoTransportRepository()).execute(transport_uid):
            case Ok(None):
                bus.publish_global()
                return HttpResponse(status=204)
            case Err(_):
                return HttpResponse(status=500)
