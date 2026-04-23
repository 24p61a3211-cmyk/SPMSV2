from students.models import Student


def is_staff_role(user):
    return bool(
        user.is_authenticated
        and (user.is_superuser or user.is_staff or getattr(user, 'role', None) in {'admin', 'teacher'})
    )


def is_parent_role(user):
    return bool(user.is_authenticated and getattr(user, 'role', None) == 'parent')


def get_accessible_students(user):
    if not user.is_authenticated:
        return Student.objects.none()
    if is_staff_role(user):
        return Student.objects.all()
    if is_parent_role(user):
        return Student.objects.filter(parent=user)
    if getattr(user, 'role', None) == 'student' and user.email:
        return Student.objects.filter(email__iexact=user.email)
    return Student.objects.none()


def user_can_access_student(user, student):
    return get_accessible_students(user).filter(pk=student.pk).exists()
