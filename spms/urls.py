"""
URL configuration for SPMS project.
"""
from django.contrib import admin
from django.urls import path, include
from spms.web_views import (
    admin_panel_view,
    dashboard_view,
    home_view,
    login_view,
    logout_view,
    student_detail_view,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/users/', include('users.urls')),
    path('api/students/', include('students.urls')),
    path('api/courses/', include('courses.urls')),
    path('api/attendance/', include('attendance.urls')),
    path('api/performance/', include('performance.urls')),
    path('api/risks/', include('risks.urls')),
    path('api/teachers/', include('teachers.urls')),
    path('api/parents/', include('parents.urls')),
    path('api/admin/', include('admin_panel.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/reports/', include('reports.urls')),

    path('', home_view, name='home'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('admin-panel/', admin_panel_view, name='admin-panel'),
    path('student/<int:student_id>/', student_detail_view, name='student-detail'),
]
