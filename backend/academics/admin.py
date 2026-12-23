from django.contrib import admin
from .models import Classroom, Subject, TeacherProfile, StudentProfile, Timetable, Evaluation, Grade, ReportCard

admin.site.register(Classroom)
admin.site.register(Subject)
admin.site.register(TeacherProfile)
admin.site.register(StudentProfile)
admin.site.register(Timetable)
admin.site.register(Evaluation)
admin.site.register(Grade)
admin.site.register(ReportCard)
