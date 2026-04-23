from decimal import Decimal

from django.db.models import Avg, Count, Q

from attendance.models import AttendanceRecord, CourseAttendanceStats, StudentAttendanceSummary
from notifications.models import Notification
from performance.models import CGPA, CoursePerformance, SemesterGPA
from risks.models import StudentRisk


ATTENDANCE_LEVEL_MAP = {
    'good': 'low',
    'medium': 'medium',
    'high': 'high',
    'critical': 'critical',
}


def refresh_students(student_ids=None):
    from students.models import Student

    queryset = Student.objects.all().order_by('id')
    if student_ids:
        queryset = queryset.filter(id__in=student_ids)

    for student in queryset:
        refresh_student_metrics(student)


def refresh_student_metrics(student):
    _refresh_attendance_metrics(student)
    _refresh_performance_metrics(student)
    _refresh_risk_metrics(student)


def _refresh_attendance_metrics(student):
    grouped_records = AttendanceRecord.objects.filter(student=student).values(
        'course_id',
        'semester',
    ).annotate(
        total_classes=Count('id'),
        classes_present=Count('id', filter=Q(status='present')),
        classes_absent=Count('id', filter=Q(status='absent')),
        classes_leave=Count('id', filter=Q(status='leave')),
    ).order_by('semester', 'course_id')

    existing_stats = {
        (item.course_id, item.semester): item.id
        for item in CourseAttendanceStats.objects.filter(student=student)
    }
    active_stats = set()

    for group in grouped_records:
        key = (group['course_id'], group['semester'])
        total = group['total_classes']
        present = group['classes_present']
        leave = group['classes_leave']
        percentage = round(((present + leave) / total) * 100, 2) if total else 0
        CourseAttendanceStats.objects.update_or_create(
            student=student,
            course_id=group['course_id'],
            semester=group['semester'],
            defaults={
                'total_classes': total,
                'classes_present': present,
                'classes_absent': group['classes_absent'],
                'classes_leave': leave,
                'attendance_percentage': Decimal(str(percentage)),
            },
        )
        active_stats.add(key)

    stale_stats = [pk for key, pk in existing_stats.items() if key not in active_stats]
    if stale_stats:
        CourseAttendanceStats.objects.filter(pk__in=stale_stats).delete()

    grouped_summaries = AttendanceRecord.objects.filter(student=student).values(
        'semester',
    ).annotate(
        total_classes=Count('id'),
        classes_present=Count('id', filter=Q(status='present')),
        classes_absent=Count('id', filter=Q(status='absent')),
        classes_leave=Count('id', filter=Q(status='leave')),
    ).order_by('semester')

    existing_summaries = {
        item.semester: item.id for item in StudentAttendanceSummary.objects.filter(student=student)
    }
    active_summaries = set()

    for group in grouped_summaries:
        total = group['total_classes']
        present = group['classes_present']
        leave = group['classes_leave']
        percentage = round(((present + leave) / total) * 100, 2) if total else 0
        risk_level = _attendance_bucket(percentage)
        StudentAttendanceSummary.objects.update_or_create(
            student=student,
            semester=group['semester'],
            defaults={
                'total_classes': total,
                'classes_present': present,
                'classes_absent': group['classes_absent'],
                'classes_leave': leave,
                'overall_attendance_percentage': Decimal(str(percentage)),
                'attendance_risk_level': risk_level,
            },
        )
        active_summaries.add(group['semester'])

    stale_summaries = [pk for semester, pk in existing_summaries.items() if semester not in active_summaries]
    if stale_summaries:
        StudentAttendanceSummary.objects.filter(pk__in=stale_summaries).delete()


def _refresh_performance_metrics(student):
    performances = CoursePerformance.objects.filter(student=student).select_related('course').order_by('semester')
    grouped = {}
    for performance in performances:
        grouped.setdefault(performance.semester, []).append(performance)

    existing_sgpas = {item.semester: item.id for item in SemesterGPA.objects.filter(student=student)}
    active_sgpas = set()

    total_credits_attempted = 0
    total_credits_earned = 0
    cumulative_points = Decimal('0.00')

    for semester, semester_performances in grouped.items():
        attempted = sum(item.course.credits for item in semester_performances)
        earned = sum(item.course.credits for item in semester_performances if item.course_status != 'failed')
        total_points = sum(Decimal(str(item.gpa or 0)) * item.course.credits for item in semester_performances)
        semester_gpa = round((float(total_points) / attempted), 2) if attempted else 0

        SemesterGPA.objects.update_or_create(
            student=student,
            semester=semester,
            defaults={
                'total_credits': attempted,
                'earned_credits': earned,
                'total_gpa_points': total_points,
                'semester_gpa': Decimal(str(semester_gpa)),
            },
        )
        active_sgpas.add(semester)
        total_credits_attempted += attempted
        total_credits_earned += earned
        cumulative_points += total_points

    stale_sgpas = [pk for semester, pk in existing_sgpas.items() if semester not in active_sgpas]
    if stale_sgpas:
        SemesterGPA.objects.filter(pk__in=stale_sgpas).delete()

    cgpa_value = round((float(cumulative_points) / total_credits_attempted), 2) if total_credits_attempted else 0
    CGPA.objects.update_or_create(
        student=student,
        defaults={
            'cgpa': Decimal(str(cgpa_value)),
            'total_credits_earned': total_credits_earned,
            'total_credits_attempted': total_credits_attempted,
            'semesters_completed': len(grouped),
        },
    )

    if Decimal(str(student.cgpa or 0)) != Decimal(str(cgpa_value)):
        student.cgpa = Decimal(str(cgpa_value))
        student.save(update_fields=['cgpa', 'updated_at'])


def _refresh_risk_metrics(student):
    _refresh_attendance_risk(student)
    _refresh_academic_risk(student)


def _refresh_attendance_risk(student):
    summary = StudentAttendanceSummary.objects.filter(student=student).order_by('-semester').first()
    if not summary or not summary.total_classes:
        _clear_risk(student, 'attendance')
        return

    risk_level = ATTENDANCE_LEVEL_MAP.get(summary.attendance_risk_level, 'low')
    if risk_level == 'low':
        _clear_risk(student, 'attendance')
        return

    score = max(0, min(100, int(round(100 - float(summary.overall_attendance_percentage)))))
    description = (
        f"Attendance is {summary.overall_attendance_percentage}% in semester {summary.semester}. "
        f"Student attended {summary.classes_present + summary.classes_leave} of {summary.total_classes} tracked classes."
    )
    _upsert_risk(student, 'attendance', risk_level, score, description)


def _refresh_academic_risk(student):
    performances = CoursePerformance.objects.filter(student=student)
    if not performances.exists():
        _clear_risk(student, 'academic')
        return

    semester = student.current_semester
    if not performances.filter(semester=semester).exists():
        semester = performances.order_by('-semester').values_list('semester', flat=True).first()

    semester_performances = performances.filter(semester=semester)
    avg_marks = float(semester_performances.aggregate(avg=Avg('total_marks'))['avg'] or 0)
    cgpa = float(student.cgpa or 0)

    if cgpa < 5.0 or avg_marks < 40:
        level = 'critical'
    elif cgpa < 6.0 or avg_marks < 50:
        level = 'high'
    elif cgpa < 7.0 or avg_marks < 60:
        level = 'medium'
    else:
        level = 'low'

    if level == 'low':
        _clear_risk(student, 'academic')
        return

    score = max(0, min(100, int(round(((10 - cgpa) * 6) + max(0, 60 - avg_marks)))))
    description = (
        f"Academic risk is rule-based from CGPA {cgpa:.2f} and average marks {avg_marks:.2f} "
        f"in semester {semester}."
    )
    _upsert_risk(student, 'academic', level, score, description)


def _upsert_risk(student, risk_type, risk_level, risk_score, description):
    existing = StudentRisk.objects.filter(student=student, risk_type=risk_type).first()
    defaults = {
        'risk_level': risk_level,
        'risk_score': risk_score,
        'description': description,
        'intervention_required': risk_level in {'medium', 'high', 'critical'},
    }

    if existing:
        defaults['status'] = 'new' if existing.status == 'resolved' else existing.status
        defaults['resolved_date'] = None if existing.status == 'resolved' else existing.resolved_date
        defaults['resolution_notes'] = '' if existing.status == 'resolved' else existing.resolution_notes
        risk = StudentRisk.objects.update_or_create(
            student=student,
            risk_type=risk_type,
            defaults=defaults,
        )[0]
    else:
        defaults['status'] = 'new'
        risk = StudentRisk.objects.create(
            student=student,
            risk_type=risk_type,
            **defaults,
        )

    _sync_parent_notification(student, risk)


def _clear_risk(student, risk_type):
    risk = StudentRisk.objects.filter(student=student, risk_type=risk_type).first()
    if risk:
        Notification.objects.filter(risk=risk).delete()
        risk.delete()


def _sync_parent_notification(student, risk):
    if not student.parent:
        Notification.objects.filter(risk=risk).delete()
        return

    notification_type = f'{risk.risk_type}_critical' if risk.risk_level == 'critical' else f'{risk.risk_type}_risk'
    title = f"{student.get_full_name()} is at {risk.risk_level.title()} {risk.get_risk_type_display().replace(' Risk', '')}"
    message = (
        f"{student.get_full_name()} has a {risk.risk_level} {risk.risk_type} risk. "
        f"{risk.description}"
    )

    Notification.objects.filter(risk=risk).exclude(recipient=student.parent).delete()
    Notification.objects.update_or_create(
        recipient=student.parent,
        risk=risk,
        defaults={
            'notification_type': notification_type,
            'title': title,
            'message': message,
            'student': student,
            'is_read': False,
            'read_at': None,
        },
    )


def _attendance_bucket(percentage):
    if percentage >= 80:
        return 'good'
    if percentage >= 75:
        return 'medium'
    if percentage >= 60:
        return 'high'
    return 'critical'
