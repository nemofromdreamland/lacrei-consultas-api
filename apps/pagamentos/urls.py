from rest_framework.routers import SimpleRouter

# SimpleRouter (com barra final), como em profissionais e consultas: sem página raiz em /api/v1/.
# As rotas de contas de recebimento, cobranças e webhook entram nas tarefas seguintes.
router = SimpleRouter()

urlpatterns = router.urls
