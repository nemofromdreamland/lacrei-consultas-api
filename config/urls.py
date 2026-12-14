from django.urls import include, path

from apps.core.views import DocumentacaoView, SchemaView

urlpatterns = [
    path("api/v1/schema/", SchemaView.as_view(), name="schema"),
    path("api/v1/docs/", DocumentacaoView.as_view(url_name="schema"), name="docs"),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/", include("apps.profissionais.urls")),
    path("api/v1/", include("apps.consultas.urls")),
    path("api/v1/", include("apps.pagamentos.urls")),
]

# Erros fora do DRF (roteamento, host inválido, middleware) também saem no envelope JSON.
handler400 = "apps.core.exceptions.bad_request"
handler403 = "apps.core.exceptions.permission_denied"
handler404 = "apps.core.exceptions.page_not_found"
handler500 = "apps.core.exceptions.server_error"
