from rest_framework.routers import SimpleRouter

from apps.pagamentos.views import CobrancaViewSet, ContaRecebimentoViewSet

# SimpleRouter (com barra final), como em profissionais e consultas: sem página raiz em /api/v1/.
# A rota do webhook entra numa tarefa seguinte.
router = SimpleRouter()
router.register("contas-recebimento", ContaRecebimentoViewSet, basename="conta-recebimento")
router.register("cobrancas", CobrancaViewSet, basename="cobranca")

urlpatterns = router.urls
