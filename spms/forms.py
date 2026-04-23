import os

from django import forms

from attendance.models import AttendanceRecord
from courses.models import Course
from students.models import Student


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput())


class WorkbookUploadForm(forms.Form):
    workbook = forms.FileField()

    def clean_workbook(self):
        workbook = self.cleaned_data['workbook']
        extension = os.path.splitext(workbook.name)[1].lower()
        if extension != '.xlsx':
            raise forms.ValidationError('Only .xlsx workbooks are supported.')
        return workbook


class AttendanceCorrectionForm(forms.Form):
    student = forms.ModelChoiceField(queryset=Student.objects.none())
    course = forms.ModelChoiceField(queryset=Course.objects.none())
    semester = forms.IntegerField(min_value=1, max_value=12)
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    status = forms.ChoiceField(choices=AttendanceRecord.STATUS_CHOICES)
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['student'].queryset = Student.objects.order_by('enrollment_id')
        self.fields['course'].queryset = Course.objects.order_by('semester', 'code')


class MarksCorrectionForm(forms.Form):
    student = forms.ModelChoiceField(queryset=Student.objects.none())
    course = forms.ModelChoiceField(queryset=Course.objects.none())
    semester = forms.IntegerField(min_value=1, max_value=12)
    internal_marks = forms.DecimalField(min_value=0, max_value=40, decimal_places=2, max_digits=4)
    exam_marks = forms.DecimalField(min_value=0, max_value=60, decimal_places=2, max_digits=4)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['student'].queryset = Student.objects.order_by('enrollment_id')
        self.fields['course'].queryset = Course.objects.order_by('semester', 'code')
