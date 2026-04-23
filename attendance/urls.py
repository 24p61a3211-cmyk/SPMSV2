from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AttendanceRecordViewSet, CourseAttendanceStatsViewSet, StudentAttendanceSummaryViewSet

router = DefaultRouter()
router.register(r'records', AttendanceRecordViewSet, basename='attendance-record')
router.register(r'course-stats', CourseAttendanceStatsViewSet, basename='course-attendance-stats')
router.register(r'summaries', StudentAttendanceSummaryViewSet, basename='student-attendance-summary')

urlpatterns = [
    path('', include(router.urls)),
]
