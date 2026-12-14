from rest_framework.routers import SimpleRouter

from apps.pagamentos.views import ContaRecebimentoViewSet

# SimpleRouter (com barra final), como em profissionais e consultas: sem página raiz em /api/v1/.
# As rotas de cobranças e do webhook entram nas tarefas seguintes.
router = SimpleRouter()
router.register("contas-recebimento", ContaRecebimentoViewSet, basename="conta-recebimento")

urlpatterns = router.urls
