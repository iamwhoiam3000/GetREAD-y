from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .forms import QuizForm, PracticeExamForm
from .models import Quiz, Question
from .models import (
    QuizAttempt,
    StudentAnswer,
    PracticeExam,
    ExamQuestion,
    ExamAttempt,
    ExamAnswer
)
from .grading import calculate_quiz_score
from datetime import timedelta

from io import BytesIO

from django.http import HttpResponse

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)
from xml.sax.saxutils import escape

from .gemini_service import (
    generate_quiz_questions,
    validate_question_grounding
)

from .question_generator import (
    prepare_generation_request,
    validate_generated_questions
)


@login_required
def create_quiz(request):

    if request.method == 'POST':

        form = QuizForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            # Check student consent before processing material
            if request.POST.get('ai_consent') != 'on':

                messages.error(
                    request,
                    "You must agree to AI processing before generating a quiz."
                )

            else:

                # Get the selected study material
                material = form.cleaned_data['material']

                # Prepare the generation request
                generation_data, message = prepare_generation_request(
                    material.extracted_text,
                    form.cleaned_data['question_type'],
                    form.cleaned_data['difficulty'],
                    form.cleaned_data['question_count']
                )

                if not generation_data:

                    messages.error(request, message)

                else:

                    try:

                        # Generate questions using Gemini
                        generated_questions = generate_quiz_questions(
                            material_text=generation_data['study_material'],
                            question_type=generation_data['question_type'],
                            difficulty=generation_data['difficulty'],
                            question_count=generation_data['question_count']
                        )

                        # Structural validation
                        is_valid, validation_message = validate_generated_questions(
                            generated_questions,
                            generation_data['question_type'],
                            generation_data['question_count']
                        )

                        if not is_valid:

                            messages.error(request, validation_message)

                        else:

                            # Content-grounding validation
                            grounding_result = validate_question_grounding(
                                material_text=generation_data['study_material'],
                                questions=generated_questions
                            )

                            if not grounding_result['all_supported']:

                                messages.error(
                                    request,
                                    "Some generated questions could not be verified against your study material. Please try again."
                                )

                            else:

                                # Save quiz and questions atomically
                                with transaction.atomic():

                                    quiz = form.save(commit=False)
                                    quiz.user = request.user
                                    quiz.save()

                                    for item in generated_questions:

                                        Question.objects.create(
                                            quiz=quiz,
                                            question_text=item['question_text'],
                                            choices=item.get('choices', []),
                                            correct_answer=item['correct_answer'],
                                            explanation=item['explanation']
                                        )

                                messages.success(
                                    request,
                                    "Your quiz and questions were generated successfully!"
                                )

                                return redirect('my_quizzes')

                    except Exception as error:

                        print("Quiz generation error:", str(error))

                        messages.error(
                            request,
                            "Quiz generation or saving failed. Please try again later."
                        )

    else:

        form = QuizForm(user=request.user)

    return render(
        request,
        'quizzes/create_quiz.html',
        {'form': form}
    )

@login_required
def my_quizzes(request):

    quizzes = Quiz.objects.filter(
        user=request.user
    ).order_by('-created_at')

    return render(
        request,
        'quizzes/my_quizzes.html',
        {'quizzes': quizzes}
    )




@login_required
def take_quiz(request, quiz_id):

    quiz = get_object_or_404(
        Quiz,
        id=quiz_id,
        user=request.user
    )

    questions = quiz.questions.all()

    if request.method == 'POST':

        submitted_answers = {}

        for question in questions:

            answer = request.POST.get(
                f'question_{question.id}',
                ''
            ).strip()

            submitted_answers[question.id] = answer

        # Automatically grade the submitted answers
        grading_result = calculate_quiz_score(
            questions,
            submitted_answers
        )

        # Save the attempt and individual answers
        with transaction.atomic():

            attempt = QuizAttempt.objects.create(
                user=request.user,
                quiz=quiz,
                score=grading_result['score'],
                total_questions=grading_result['total_questions'],
                percentage=grading_result['percentage']
            )

            for result in grading_result['results']:

                question = questions.get(
                    id=result['question_id']
                )

                StudentAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    submitted_answer=result['submitted_answer'],
                    is_correct=result['is_correct']
                )

        messages.success(
            request,
            "Your quiz was graded and your results were saved successfully!"
        )

        return redirect(
            'quiz_result',
            attempt_id=attempt.id
        )

    return render(
        request,
        'quizzes/take_quiz.html',
        {
            'quiz': quiz,
            'questions': questions
        }
    )


@login_required
def quiz_result(request, attempt_id):

    attempt = get_object_or_404(
        QuizAttempt,
        id=attempt_id,
        user=request.user
    )

    answers = attempt.answers.select_related(
        'question'
    ).all()

    return render(
        request,
        'quizzes/quiz_result.html',
        {
            'attempt': attempt,
            'answers': answers
        }
    )

@login_required
def create_practice_exam(request):

    if request.method == 'POST':

        form = PracticeExamForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():

            if request.POST.get('ai_consent') != 'on':

                messages.error(
                    request,
                    "You must agree to AI processing before generating an exam."
                )

            else:

                material = form.cleaned_data['material']

                generation_data, message = prepare_generation_request(
                    material.extracted_text,
                    form.cleaned_data['question_type'],
                    form.cleaned_data['difficulty'],
                    form.cleaned_data['question_count']
                )

                if not generation_data:

                    messages.error(request, message)

                else:

                    try:

                        generated_questions = generate_quiz_questions(
                            material_text=generation_data['study_material'],
                            question_type=generation_data['question_type'],
                            difficulty=generation_data['difficulty'],
                            question_count=generation_data['question_count']
                        )

                        is_valid, validation_message = validate_generated_questions(
                            generated_questions,
                            generation_data['question_type'],
                            generation_data['question_count']
                        )

                        if not is_valid:

                            messages.error(request, validation_message)

                        else:

                            grounding_result = validate_question_grounding(
                                material_text=generation_data['study_material'],
                                questions=generated_questions
                            )

                            if not grounding_result['all_supported']:

                                messages.error(
                                    request,
                                    "Some generated questions could not be verified against your study material."
                                )

                            else:

                                with transaction.atomic():

                                    exam = form.save(commit=False)
                                    exam.user = request.user
                                    exam.save()

                                    for item in generated_questions:

                                        ExamQuestion.objects.create(
                                            exam=exam,
                                            question_text=item['question_text'],
                                            choices=item.get('choices', []),
                                            correct_answer=item['correct_answer'],
                                            explanation=item['explanation']
                                        )

                                messages.success(
                                    request,
                                    "Your practice exam was generated successfully!"
                                )

                                return redirect('my_practice_exams')

                    except Exception as error:

                        print("Practice exam generation error:", str(error))

                        messages.error(
                            request,
                            "Practice exam generation failed. Please try again later."
                        )

    else:

        form = PracticeExamForm(user=request.user)

    return render(
        request,
        'quizzes/create_practice_exam.html',
        {'form': form}
    )

@login_required
def my_practice_exams(request):

    exams = PracticeExam.objects.filter(
        user=request.user
    ).select_related(
        'material'
    ).order_by('-created_at')

    attempts = ExamAttempt.objects.filter(
        user=request.user,
        completed_at__isnull=False
    ).select_related(
        'exam'
    ).order_by('-completed_at')

    unfinished_attempts = ExamAttempt.objects.filter(
        user=request.user,
        completed_at__isnull=True
    ).select_related(
        'exam'
    ).order_by('-started_at')

    return render(
        request,
        'quizzes/my_practice_exams.html',
        {
            'exams': exams,
            'attempts': attempts,
            'unfinished_attempts': unfinished_attempts,
        }
    )

@login_required
def start_practice_exam(request, exam_id):

    if request.method != 'POST':
        return redirect('my_practice_exams')

    # Only allow students to access their own exams
    exam = get_object_or_404(
        PracticeExam,
        id=exam_id,
        user=request.user
    )

    questions = exam.questions.all()

    if not questions.exists():

        messages.error(
            request,
            "This practice exam has no questions."
        )

        return redirect('my_practice_exams')

    # Check whether the student already has an unfinished attempt
    attempt = ExamAttempt.objects.filter(
        user=request.user,
        exam=exam,
        completed_at__isnull=True
    ).order_by('-started_at').first()

    # Create a new attempt only if none exists
    if attempt is None:

        attempt = ExamAttempt.objects.create(
            user=request.user,
            exam=exam,
            total_questions=questions.count()
        )

    # Continue the existing attempt or open the new one
    return redirect(
        'take_practice_exam',
        attempt_id=attempt.id
    )



@login_required
def take_practice_exam(request, attempt_id):

    with transaction.atomic():

        attempt = get_object_or_404(
            ExamAttempt.objects.select_for_update(),
            id=attempt_id,
            user=request.user,
            completed_at__isnull=True
        )

        exam = attempt.exam
        questions = exam.questions.all()

        deadline = attempt.started_at + timedelta(
            minutes=exam.time_limit
        )

        # Automatically submit expired exams
        if timezone.now() > deadline:

            submitted_answers = {
                question.id: ''
                for question in questions
            }

            process_practice_exam_submission(
                attempt,
                submitted_answers
            )

            messages.warning(
                request,
                "Your time expired. Your exam was submitted automatically."
            )

            return redirect(
                'practice_exam_result',
                attempt_id=attempt.id
            )

    context = {
        'attempt': attempt,
        'exam': exam,
        'questions': questions,
        'deadline': deadline.timestamp() * 1000,
    }

    return render(
        request,
        'quizzes/take_practice_exam.html',
        context
    )


def process_practice_exam_submission(attempt, submitted_answers):

    exam = attempt.exam
    questions = exam.questions.all()

    # Automatically grade the exam
    grading_result = calculate_quiz_score(
        questions,
        submitted_answers
    )

    # Save the exam results
    attempt.score = grading_result['score']
    attempt.total_questions = grading_result['total_questions']
    attempt.percentage = grading_result['percentage']
    attempt.completed_at = timezone.now()
    attempt.save()

    # Save individual answers
    for result in grading_result['results']:

        question = questions.get(
            id=result['question_id']
        )

        ExamAnswer.objects.create(
            attempt=attempt,
            question=question,
            submitted_answer=result['submitted_answer'],
            is_correct=result['is_correct']
        )

    return grading_result


@login_required
def submit_practice_exam(request, attempt_id):

    if request.method != 'POST':
        return redirect('my_practice_exams')

    with transaction.atomic():

        attempt = get_object_or_404(
            ExamAttempt.objects.select_for_update(),
            id=attempt_id,
            user=request.user,
            completed_at__isnull=True
        )

        exam = attempt.exam
        questions = exam.questions.all()

        deadline = attempt.started_at + timedelta(
            minutes=exam.time_limit
        )

        time_expired = timezone.now() > deadline

        submitted_answers = {}

        for question in questions:

            if time_expired:
                answer = ''
            else:
                answer = request.POST.get(
                    f'question_{question.id}',
                    ''
                ).strip()

            submitted_answers[question.id] = answer

        process_practice_exam_submission(
            attempt,
            submitted_answers
        )

    if time_expired:
        messages.warning(
            request,
            "Your time expired. Your exam was submitted automatically."
        )
    else:
        messages.success(
            request,
            "Your practice exam was submitted and graded successfully!"
        )

    return redirect(
        'practice_exam_result',
        attempt_id=attempt.id
    )

@login_required
def practice_exam_result(request, attempt_id):

    attempt = get_object_or_404(
        ExamAttempt,
        id=attempt_id,
        user=request.user,
        completed_at__isnull=False
    )

    answers = attempt.answers.select_related(
        'question'
    ).all()

    questions = attempt.exam.questions.all()

    context = {
        'attempt': attempt,
        'exam': attempt.exam,
        'answers': answers,
        'questions': questions,
    }

    return render(
        request,
        'quizzes/practice_exam_result.html',
        context
    )

@login_required
def print_practice_exam(request, attempt_id):

    attempt = get_object_or_404(
        ExamAttempt,
        id=attempt_id,
        user=request.user,
        completed_at__isnull=False
    )

    exam = attempt.exam

    questions = exam.questions.all()

    context = {
        'attempt': attempt,
        'exam': exam,
        'questions': questions,
    }

    return render(
        request,
        'quizzes/print_practice_exam.html',
        context
    )


@login_required
def download_practice_exam_pdf(request, attempt_id):

    attempt = get_object_or_404(
        ExamAttempt,
        id=attempt_id,
        user=request.user,
        completed_at__isnull=False
    )

    exam = attempt.exam
    questions = exam.questions.all()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ExamTitle',
        parent=styles['Title'],
        fontName='Helvetica-Bold',
        fontSize=19,
        leading=24,
        textColor=colors.HexColor('#4f46e5'),
        alignment=TA_CENTER,
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748b'),
        alignment=TA_CENTER,
        spaceAfter=20
    )

    question_style = ParagraphStyle(
        'Question',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=16,
        spaceAfter=8
    )

    choice_style = ParagraphStyle(
        'Choice',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        leftIndent=12,
        spaceAfter=4
    )

    answer_style = ParagraphStyle(
        'CorrectAnswer',
        parent=styles['Normal'],
        fontSize=10,
        leading=15,
        spaceBefore=8,
        spaceAfter=8
    )

    explanation_style = ParagraphStyle(
        'Explanation',
        parent=styles['Normal'],
        fontSize=10,
        leading=15
    )

    info_style = ParagraphStyle(
        'ExamInfo',
        parent=styles['Normal'],
        fontSize=10,
        leading=15
    )

    story = []

    story.append(Paragraph("GetREAD-y", title_style))
    story.append(
        Paragraph(
            escape(exam.title) + " - Study Copy",
            subtitle_style
        )
    )

    info_data = [
        [
            Paragraph(
                f"<b>Total Questions:</b> {questions.count()}",
                info_style
            ),
            Paragraph(
                f"<b>Score:</b> {attempt.score} / {attempt.total_questions}",
                info_style
            )
        ],
        [
            Paragraph(
                f"<b>Percentage:</b> {attempt.percentage}%",
                info_style
            ),
            Paragraph(
                f"<b>Completed:</b> {attempt.completed_at.strftime('%b %d, %Y')}",
                info_style
            )
        ]
    ]

    info_table = Table(
        info_data,
        colWidths=[87 * mm, 87 * mm]
    )

    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))

    story.append(info_table)
    story.append(Spacer(1, 20))

    for index, question in enumerate(questions, start=1):

        question_content = []

        question_content.append(
            Paragraph(
                f"Question {index}: {escape(question.question_text)}",
                question_style
            )
        )

        if question.choices:

            for choice_index, choice in enumerate(question.choices):

                letter = chr(65 + choice_index)

                question_content.append(
                    Paragraph(
                        f"{letter}. {escape(str(choice))}",
                        choice_style
                    )
                )

        correct_answer = Paragraph(
            f"<b>Correct Answer:</b> {escape(str(question.correct_answer))}",
            answer_style
        )

        explanation = Paragraph(
            f"<b>Explanation:</b> {escape(str(question.explanation or 'No explanation available.'))}",
            explanation_style
        )

        question_content.append(correct_answer)
        question_content.append(explanation)

        question_table = Table(
            [[question_content]],
            colWidths=[174 * mm]
        )

        question_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#e2e8f0')),
            ('BACKGROUND', (0, 0), (-1, -1), colors.white),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ]))

        story.append(KeepTogether([question_table]))
        story.append(Spacer(1, 12))

    document.build(story)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(
        pdf,
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="practice_exam_{attempt.id}.pdf"'
    )

    return response

@login_required
def my_results(request):

    # Get completed regular quiz attempts
    quiz_attempts = QuizAttempt.objects.filter(
        user=request.user
    ).select_related(
        'quiz',
        'quiz__material'
    ).order_by('-completed_at')

    # Get completed practice exam attempts
    exam_attempts = ExamAttempt.objects.filter(
        user=request.user,
        completed_at__isnull=False
    ).select_related(
        'exam',
        'exam__material'
    ).order_by('-completed_at')

    # Calculate overall statistics
    total_attempts = (
        quiz_attempts.count() + exam_attempts.count()
    )

    all_percentages = list(
        quiz_attempts.values_list('percentage', flat=True)
    ) + list(
        exam_attempts.values_list('percentage', flat=True)
    )

    average_score = (
        sum(all_percentages) / len(all_percentages)
        if all_percentages else 0
    )

    context = {
        'quiz_attempts': quiz_attempts,
        'exam_attempts': exam_attempts,
        'total_attempts': total_attempts,
        'average_score': average_score,
    }

    return render(
        request,
        'quizzes/my_results.html',
        context
    )