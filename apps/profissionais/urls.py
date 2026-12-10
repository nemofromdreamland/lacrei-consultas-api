from rest_framework.routers import SimpleRouter

from apps.profissionais.views import ProfissionalViewSet

# SimpleRouter (com barra final) para não criar a página raiz /api/v1/ (R9).
router = SimpleRouter()
router.register("profissionais", ProfissionalViewSet, basename="profissional")

urlpatterns = router.urls
