from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CoursePerformanceViewSet, SemesterGPAViewSet, CGPAViewSet

router = DefaultRouter()
router.register(r'courses', CoursePerformanceViewSet, basename='course-performance')
router.register(r'semester-gpa', SemesterGPAViewSet, basename='semester-gpa')
router.register(r'cgpa', CGPAViewSet, basename='cgpa')

urlpatterns = [
    path('', include(router.urls)),
]
