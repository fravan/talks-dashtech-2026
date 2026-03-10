from django.urls import path

from app.controllers import InvoiceController, InvoicesController, TransportsController

from . import views

urlpatterns = [
    path("", views.index),
    path("updates", views.updates),
    path("invoices", InvoicesController.as_view()),
    path("invoices/<str:uid>", InvoiceController.as_view()),
    path("invoices/<str:uid>/<str:action_route>", InvoiceController.as_view()),
    path("transports", TransportsController.as_view()),
]
