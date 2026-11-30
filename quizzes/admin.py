from django.contrib import admin

from .models import (
    Quiz,
    Question,
    QuizAttempt,
    StudentAnswer,
    PracticeExam,
    ExamQuestion,
    ExamAttempt,
    ExamAnswer
)

admin.site.register(Quiz)
admin.site.register(Question)
admin.site.register(QuizAttempt)
admin.site.register(StudentAnswer)

admin.site.register(PracticeExam)
admin.site.register(ExamQuestion)
admin.site.register(ExamAttempt)
admin.site.register(ExamAnswer)