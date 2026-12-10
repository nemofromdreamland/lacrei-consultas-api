from django.urls import path

from apps.core.autenticacao import ObterTokenView, RenovarTokenView
from apps.core.views import HealthView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/token/", ObterTokenView.as_view(), name="token_obter"),
    path("auth/token/refresh/", RenovarTokenView.as_view(), name="token_renovar"),
]
