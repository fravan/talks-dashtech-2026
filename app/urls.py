from django.urls import path
from . import views

urlpatterns = [
    path('', views.index),
    path('invoices/create', views.create_invoice),
    path('transports/create', views.create_transport),
    path('updates', views.updates),
    path('updates/<str:uid>', views.updates_invoice),
    path('<str:uid>', views.invoice_detail),
    path('<str:uid>/add-transport', views.add_transport),
    path('<str:uid>/finalize', views.finalize_invoice),
]
