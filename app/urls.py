from django.urls import path
from . import views

urlpatterns = [
    path('', views.index),
    path('updates', views.updates),
    path('invoices/create', views.create_invoice),
    path('invoices/add-transport', views.add_transport),
    path('invoices/finalize', views.finalize_invoice),
]
