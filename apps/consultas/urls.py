from rest_framework.routers import SimpleRouter

from apps.consultas.views import ConsultaViewSet

# SimpleRouter (com barra final), como em profissionais: sem página raiz em /api/v1/.
router = SimpleRouter()
router.register("consultas", ConsultaViewSet, basename="consulta")

urlpatterns = router.urls
