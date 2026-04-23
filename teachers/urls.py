from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TeacherDashboardViewSet

router = DefaultRouter()
router.register(r'dashboard', TeacherDashboardViewSet, basename='teacher-dashboard')

urlpatterns = [
    path('', include(router.urls)),
]
