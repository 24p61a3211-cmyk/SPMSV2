from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import StudentRiskViewSet, StudentInterventionViewSet

router = DefaultRouter()
router.register(r'risks', StudentRiskViewSet, basename='student-risk')
router.register(r'interventions', StudentInterventionViewSet, basename='student-intervention')

urlpatterns = [
    path('', include(router.urls)),
]
