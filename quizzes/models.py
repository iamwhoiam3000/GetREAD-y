

from django.db import models
from django.conf import settings


class Quiz(models.Model):
    QUESTION_TYPES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True or False'),
        ('identification', 'Identification'),
    ]

    DIFFICULTY_LEVELS = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    title = models.CharField(max_length=200)
    question_type = models.CharField(
        max_length=30,
        choices=QUESTION_TYPES,
        default='multiple_choice'
    )
    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_LEVELS,
        default='medium'
    )
    question_count = models.PositiveIntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    material = models.ForeignKey(
        'materials.StudyMaterial',
        on_delete=models.CASCADE,
        related_name='quizzes'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quizzes'
    )

    def __str__(self):
        return self.title


class Question(models.Model):
    question_text = models.TextField()
    choices = models.JSONField(default=list, blank=True)
    correct_answer = models.TextField()
    explanation = models.TextField(blank=True)

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='questions'
    )

    def __str__(self):
        return self.question_text[:100]


class QuizAttempt(models.Model):
    score = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    completed_at = models.DateTimeField(auto_now_add=True)

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='attempts'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_attempts'
    )

    def __str__(self):
        return f"{self.user} - {self.quiz}"


class StudentAnswer(models.Model):
    submitted_answer = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)

    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name='answers'
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='student_answers'
    )

    def __str__(self):
        return f"Answer by {self.attempt.user}"


class PracticeExam(models.Model):
    QUESTION_TYPES = [
        ('multiple_choice', 'Multiple Choice'),
        ('true_false', 'True or False'),
        ('identification', 'Identification'),
    ]

    DIFFICULTY_LEVELS = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    TIME_LIMITS = [
        (15, '15 Minutes'),
        (30, '30 Minutes'),
        (60, '60 Minutes'),
        (90, '90 Minutes'),
    ]

    title = models.CharField(max_length=200)
    question_type = models.CharField(
        max_length=30,
        choices=QUESTION_TYPES,
        default='multiple_choice'
    )
    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_LEVELS,
        default='medium'
    )
    question_count = models.PositiveIntegerField(default=20)
    time_limit = models.PositiveIntegerField(
        choices=TIME_LIMITS,
        default=30
    )
    created_at = models.DateTimeField(auto_now_add=True)

    material = models.ForeignKey(
        'materials.StudyMaterial',
        on_delete=models.CASCADE,
        related_name='practice_exams'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='practice_exams'
    )

    def __str__(self):
        return self.title


class ExamQuestion(models.Model):
    question_text = models.TextField()
    choices = models.JSONField(default=list, blank=True)
    correct_answer = models.TextField()
    explanation = models.TextField(blank=True)

    exam = models.ForeignKey(
        PracticeExam,
        on_delete=models.CASCADE,
        related_name='questions'
    )

    def __str__(self):
        return self.question_text[:100]


class ExamAttempt(models.Model):
    score = models.PositiveIntegerField(default=0)
    total_questions = models.PositiveIntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exam_attempts'
    )
    exam = models.ForeignKey(
        PracticeExam,
        on_delete=models.CASCADE,
        related_name='attempts'
    )

    def __str__(self):
        return f"{self.user} - {self.exam}"


class ExamAnswer(models.Model):
    submitted_answer = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)

    attempt = models.ForeignKey(
        ExamAttempt,
        on_delete=models.CASCADE,
        related_name='answers'
    )
    question = models.ForeignKey(
        ExamQuestion,
        on_delete=models.CASCADE,
        related_name='student_answers'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'question'],
                name='unique_answer_per_exam_question'
            )
        ]

    def __str__(self):
        return f"Answer by {self.attempt.user}"
