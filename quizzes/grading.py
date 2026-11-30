
def check_answer(submitted_answer, correct_answer):

    # Remove unnecessary spaces
    submitted = submitted_answer.strip()
    correct = correct_answer.strip()

    # Compare answers without considering capitalization
    return submitted.casefold() == correct.casefold()


def calculate_quiz_score(questions, submitted_answers):

    score = 0
    results = []

    for question in questions:

        submitted_answer = submitted_answers.get(
            question.id,
            ''
        )

        is_correct = check_answer(
            submitted_answer,
            question.correct_answer
        )

        if is_correct:
            score += 1

        results.append({
            'question_id': question.id,
            'question_text': question.question_text,
            'submitted_answer': submitted_answer,
            'correct_answer': question.correct_answer,
            'explanation': question.explanation,
            'is_correct': is_correct
        })

    total_questions = len(results)

    percentage = (
        (score / total_questions) * 100
        if total_questions > 0
        else 0
    )

    return {
        'score': score,
        'total_questions': total_questions,
        'percentage': round(percentage, 2),
        'results': results
    }
