import json

from django.contrib import messages
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from attendance.models import AttendanceRecord, StudentAttendanceSummary
from courses.models import Course, Enrollment
from notifications.models import Notification
from performance.models import CGPA, CoursePerformance, SemesterGPA
from risks.models import StudentIntervention, StudentRisk
from students.models import Student

from .access import get_accessible_students, is_parent_role, is_staff_role, user_can_access_student
from .forms import AttendanceCorrectionForm, LoginForm, MarksCorrectionForm, WorkbookUploadForm
from .services import import_workbook, refresh_student_metrics


def home_view(request):
    if request.user.is_authenticated:
        if is_parent_role(request.user):
            return redirect('dashboard')
        if is_staff_role(request.user):
            return redirect('admin-panel')
    return redirect('login')


def login_view(request):
    if request.user.is_authenticated:
        return home_view(request)

    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
        )
        if user is None:
            messages.error(request, 'Invalid username or password.')
        elif not user.is_active:
            messages.error(request, 'This account is inactive.')
        else:
            django_login(request, user)
            messages.success(request, f"Welcome back, {user.first_name or user.username}.")
            return redirect('dashboard' if is_parent_role(user) else 'admin-panel')

    return render(request, 'login.html', {'form': form})


@login_required
def logout_view(request):
    django_logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('login')


@login_required
def dashboard_view(request):
    if is_staff_role(request.user):
        return redirect('admin-panel')
    if not is_parent_role(request.user):
        return HttpResponseForbidden('Only parent accounts can access this dashboard.')

    students = list(get_accessible_students(request.user).order_by('enrollment_id'))
    selected_student = None
    student_id = request.GET.get('student_id')
    if student_id:
        for student in students:
            if str(student.id) == student_id:
                selected_student = student
                break
    if selected_student is None and students:
        selected_student = students[0]

    context = {
        'students': students,
        'selected_student': selected_student,
        'notifications': Notification.objects.filter(recipient=request.user).select_related('student', 'risk')[:6],
    }
    if selected_student:
        context.update(_build_student_context(selected_student))
    return render(request, 'dashboard.html', context)


@login_required
def admin_panel_view(request):
    if not is_staff_role(request.user):
        return HttpResponseForbidden('Only staff users can access this page.')

    upload_form = WorkbookUploadForm()
    attendance_form = AttendanceCorrectionForm(prefix='attendance')
    marks_form = MarksCorrectionForm(prefix='marks')
    import_result = None

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'upload_workbook':
            upload_form = WorkbookUploadForm(request.POST, request.FILES)
            if upload_form.is_valid():
                import_result = import_workbook(upload_form.cleaned_data['workbook'])
                if import_result.success:
                    counts = ', '.join(
                        f"{label}: +{import_result.created[label]} new / {import_result.updated[label]} updated"
                        for label in ['users', 'students', 'courses', 'enrollments', 'attendance', 'marks']
                    )
                    messages.success(request, f'Workbook imported successfully. {counts}.')
                    return redirect('admin-panel')
                messages.error(request, 'Workbook import failed. Fix the row-level errors below and upload again.')
        elif action == 'save_attendance':
            attendance_form = AttendanceCorrectionForm(request.POST, prefix='attendance')
            if attendance_form.is_valid():
                student = attendance_form.cleaned_data['student']
                AttendanceRecord.objects.update_or_create(
                    student=student,
                    course=attendance_form.cleaned_data['course'],
                    date=attendance_form.cleaned_data['date'],
                    semester=attendance_form.cleaned_data['semester'],
                    defaults={
                        'status': attendance_form.cleaned_data['status'],
                        'notes': attendance_form.cleaned_data['notes'],
                    },
                )
                refresh_student_metrics(student)
                messages.success(request, f"Attendance saved for {student.get_full_name()}.")
                return redirect('admin-panel')
        elif action == 'save_marks':
            marks_form = MarksCorrectionForm(request.POST, prefix='marks')
            if marks_form.is_valid():
                student = marks_form.cleaned_data['student']
                CoursePerformance.objects.update_or_create(
                    student=student,
                    course=marks_form.cleaned_data['course'],
                    semester=marks_form.cleaned_data['semester'],
                    defaults={
                        'internal_marks': marks_form.cleaned_data['internal_marks'],
                        'exam_marks': marks_form.cleaned_data['exam_marks'],
                    },
                )
                refresh_student_metrics(student)
                messages.success(request, f"Marks saved for {student.get_full_name()}.")
                return redirect('admin-panel')

    student_rows = []
    risks_by_student = {}
    for risk in StudentRisk.objects.select_related('student').exclude(status='resolved').order_by('student_id', '-last_updated'):
        risks_by_student.setdefault(risk.student_id, risk)

    for student in Student.objects.select_related('parent').order_by('enrollment_id'):
        summary = StudentAttendanceSummary.objects.filter(
            student=student,
            semester=student.current_semester,
        ).first() or StudentAttendanceSummary.objects.filter(student=student).order_by('-semester').first()
        risk = risks_by_student.get(student.id)
        student_rows.append({
            'student': student,
            'attendance': float(summary.overall_attendance_percentage) if summary else None,
            'attendance_risk': summary.attendance_risk_level if summary else 'no-data',
            'risk': risk,
        })

    context = {
        'upload_form': upload_form,
        'attendance_form': attendance_form,
        'marks_form': marks_form,
        'import_result': import_result,
        'student_rows': student_rows[:60],
        'dashboard_stats': {
            'student_count': Student.objects.count(),
            'course_count': Course.objects.count(),
            'linked_parent_count': Student.objects.exclude(parent__isnull=True).values('parent').distinct().count(),
            'active_risk_count': StudentRisk.objects.exclude(status='resolved').count(),
            'average_attendance': float(StudentAttendanceSummary.objects.aggregate(avg=Avg('overall_attendance_percentage'))['avg'] or 0),
            'average_cgpa': float(CGPA.objects.aggregate(avg=Avg('cgpa'))['avg'] or 0),
        },
        'sheet_contract': {
            'users': ['username', 'email', 'first_name', 'last_name', 'role', 'password', 'phone', 'college_name', 'is_active'],
            'students': ['enrollment_id', 'first_name', 'last_name', 'email', 'phone', 'date_of_birth', 'parent_username', 'program', 'specialization', 'admission_year', 'current_semester', 'status'],
            'courses': ['code', 'name', 'description', 'course_type', 'credits', 'semester', 'program', 'instructor_username'],
            'enrollments': ['enrollment_id', 'course_code', 'semester', 'status'],
            'attendance': ['enrollment_id', 'course_code', 'date', 'status', 'semester', 'notes'],
            'marks': ['enrollment_id', 'course_code', 'semester', 'internal_marks', 'exam_marks'],
        },
    }
    return render(request, 'admin_panel.html', context)


@login_required
def student_detail_view(request, student_id):
    student = get_object_or_404(Student.objects.select_related('parent'), pk=student_id)
    if not user_can_access_student(request.user, student):
        return HttpResponseForbidden('You do not have access to this student.')

    context = {
        'selected_student': student,
        **_build_student_context(student, limit_attendance=120),
        'attendance_records': AttendanceRecord.objects.filter(student=student).select_related('course').order_by('-date')[:120],
        'semester_gpas': SemesterGPA.objects.filter(student=student).order_by('semester'),
        'interventions': StudentIntervention.objects.filter(student=student).select_related('risk').order_by('-intervention_date')[:20],
    }
    return render(request, 'student_detail.html', context)


def _build_student_context(student, limit_attendance=40):
    summaries = list(StudentAttendanceSummary.objects.filter(student=student).order_by('semester'))
    performances = list(
        CoursePerformance.objects.filter(student=student).select_related('course').order_by('semester', 'course__code')
    )
    risks = list(StudentRisk.objects.filter(student=student).order_by('-last_updated'))
    current_summary = next((item for item in summaries if item.semester == student.current_semester), summaries[-1] if summaries else None)
    cgpa_record = CGPA.objects.filter(student=student).first()
    current_semester_performances = [item for item in performances if item.semester == student.current_semester] or performances
    current_courses = Enrollment.objects.filter(student=student, semester=student.current_semester).select_related('course')

    average_marks = round(
        sum(float(item.total_marks or 0) for item in current_semester_performances) / len(current_semester_performances),
        2,
    ) if current_semester_performances else 0

    attendance_points = [
        {
            'label': f"Sem {summary.semester}",
            'value': float(summary.overall_attendance_percentage),
        }
        for summary in summaries
    ]
    marks_points = [
        {
            'label': performance.course.code,
            'value': float(performance.total_marks or 0),
        }
        for performance in current_semester_performances
    ]
    worst_risk = _pick_worst_risk(risks)

    return {
        'attendance_summary': current_summary,
        'cgpa_record': cgpa_record,
        'performances': performances,
        'risks': risks,
        'current_courses': current_courses,
        'average_marks': average_marks,
        'risk_label': worst_risk.risk_level.title() if worst_risk else 'Stable',
        'risk_type': worst_risk.get_risk_type_display() if worst_risk else 'Monitoring',
        'attendance_chart_json': json.dumps(attendance_points),
        'marks_chart_json': json.dumps(marks_points),
        'recent_attendance': AttendanceRecord.objects.filter(student=student).select_related('course').order_by('-date')[:limit_attendance],
    }


def _pick_worst_risk(risks):
    weight = {'critical': 3, 'high': 2, 'medium': 1, 'low': 0}
    ranked = sorted(risks, key=lambda item: weight.get(item.risk_level, 0), reverse=True)
    return ranked[0] if ranked else None
