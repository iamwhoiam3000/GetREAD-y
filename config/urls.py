"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.conf.urls.static import static

from quizzes.models import QuizAttempt, ExamAttempt
from materials.models import StudyMaterial

def home(request):
    return render(request, 'home.html')


@login_required
def dashboard(request):

    attempts = QuizAttempt.objects.filter(
    user=request.user
    ).select_related(
        'quiz'
    ).order_by('-completed_at')

    exam_attempts = ExamAttempt.objects.filter(
    user=request.user,
    completed_at__isnull=False
    ).select_related(
        'exam'
    ).order_by('-completed_at')

    materials = StudyMaterial.objects.filter(
    user=request.user
    )

    total_materials = materials.count()

    # Count uploaded materials by file type
    pdf_count = materials.filter(
        file__iendswith='.pdf'
    ).count()

    docx_count = materials.filter(
        file__iendswith='.docx'
    ).count()

    pptx_count = materials.filter(
        file__iendswith='.pptx'
    ).count()

    total_quizzes_completed = attempts.count()

    average_score = (
        sum(attempt.percentage for attempt in attempts) / total_quizzes_completed
        if total_quizzes_completed > 0
        else 0
    )

    highest_score = max(
        (attempt.percentage for attempt in attempts),
        default=0
    )

    total_practice_exams_completed = exam_attempts.count()

    average_practice_exam_score = (
        sum(attempt.percentage for attempt in exam_attempts)
        / total_practice_exams_completed
        if total_practice_exams_completed > 0
        else 0
    )

    highest_practice_exam_score = max(
        (attempt.percentage for attempt in exam_attempts),
        default=0
    )

    context = {
        'total_materials': total_materials,
        'pdf_count': pdf_count,
        'docx_count': docx_count,
        'pptx_count': pptx_count,

        'total_quizzes_completed': total_quizzes_completed,
        'average_score': round(average_score, 2),
        'highest_score': round(highest_score, 2),
        'attempts': attempts,

        'total_practice_exams_completed': total_practice_exams_completed,
        'average_practice_exam_score': round(average_practice_exam_score, 2),
        'highest_practice_exam_score': round(highest_practice_exam_score, 2),
        'exam_attempts': exam_attempts,
    }

    return render(
        request,
        'dashboard.html',
        context
    )


urlpatterns = [
    path('admin/', admin.site.urls),

    path('', home, name='home'),

    path('dashboard/', dashboard, name='dashboard'),

    path('accounts/', include('accounts.urls')),

    path('materials/', include('materials.urls')),

    path('quizzes/', include('quizzes.urls')),

    path('converter/', include('converter.urls')),
]


# Serve uploaded files during local development only
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )