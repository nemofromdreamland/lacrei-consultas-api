from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.pagamentos.views import CobrancaViewSet, ContaRecebimentoViewSet, WebhookAsaasView

# SimpleRouter (com barra final), como em profissionais e consultas: sem página raiz em /api/v1/.
router = SimpleRouter()
router.register("contas-recebimento", ContaRecebimentoViewSet, basename="conta-recebimento")
router.register("cobrancas", CobrancaViewSet, basename="cobranca")

urlpatterns = [
    # Única rota sem JWT (P3): autenticada pelo token próprio da Asaas (contracts/webhook-asaas.md).
    path("webhooks/asaas/", WebhookAsaasView.as_view(), name="webhook_asaas"),
    *router.urls,
]
