from django.urls import path
from . import views

urlpatterns = [
    # Regular quizzes
    path('create/', views.create_quiz, name='create_quiz'),
    path('my-quizzes/', views.my_quizzes, name='my_quizzes'),
    path('<int:quiz_id>/take/', views.take_quiz, name='take_quiz'),

    path(
        'results/<int:attempt_id>/',
        views.quiz_result,
        name='quiz_result'
    ),

    path(
        'my-results/',
        views.my_results,
        name='my_results'
    ),

    # Practice exams
    path(
        'practice-exams/',
        views.my_practice_exams,
        name='my_practice_exams'
    ),

    path(
        'practice-exams/create/',
        views.create_practice_exam,
        name='create_practice_exam'
    ),

    path(
        'practice-exams/<int:exam_id>/start/',
        views.start_practice_exam,
        name='start_practice_exam'
    ),

    path(
        'practice-exams/attempt/<int:attempt_id>/',
        views.take_practice_exam,
        name='take_practice_exam'
    ),

    path(
        'practice-exams/attempt/<int:attempt_id>/submit/',
        views.submit_practice_exam,
        name='submit_practice_exam'
    ),

    path(
        'practice-exams/attempt/<int:attempt_id>/results/',
        views.practice_exam_result,
        name='practice_exam_result'
    ),

    path(
    'practice-exams/attempt/<int:attempt_id>/print/',
    views.print_practice_exam,
    name='print_practice_exam'
    ),

    path(
    'practice-exams/attempt/<int:attempt_id>/pdf/',
    views.download_practice_exam_pdf,
    name='download_practice_exam_pdf'
    ),
]