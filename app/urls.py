from django.urls import path

from app.controllers import IndexController, InvoiceController, InvoicesController, TransportsController

urlpatterns = [
    # Index
    path("", IndexController.as_view()),
    path("updates", IndexController.as_view(), {"action_route": "updates"}),

    # Invoices
    path("invoices", InvoicesController.as_view()),
    path("invoices/<str:uid>", InvoiceController.as_view()),
    path("invoices/<str:uid>/<path:action_route>", InvoiceController.as_view()),

    # Transports
    path("transports", TransportsController.as_view()),
]
