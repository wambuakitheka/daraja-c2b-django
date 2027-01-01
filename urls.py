from django.urls import path
from c2b import views

urlpatterns = [
    path("", views.home),
    path("register/", views.register),
    path("simulate/", views.simulate),
    path("hooks/<str:token>/<str:kind>/", views.callback),
]
