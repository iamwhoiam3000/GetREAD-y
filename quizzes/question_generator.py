def validate_material_text(text):

    if not text:
        return False, "No text was extracted from this material."

    cleaned_text = text.strip()

    if len(cleaned_text) > 20000:
        return False, "Study material is too long. Please use a shorter document (maximum 20,000 characters)."

    if len(cleaned_text) < 100:
        return False, "The material does not contain enough text to generate questions."

    return True, "Material is ready for question generation."

def prepare_generation_request(
    text,
    question_type,
    difficulty,
    question_count
):

    # Validate the study material
    is_valid, message = validate_material_text(text)

    if not is_valid:
        return None, message

    # Validate the quiz settings
    is_valid, message = validate_quiz_settings(
        question_type,
        difficulty,
        question_count
    )

    if not is_valid:
        return None, message

    # Prepare the generation request
    request_data = {
        "study_material": text.strip(),
        "question_type": question_type,
        "difficulty": difficulty,
        "question_count": question_count,
    }

    return request_data, "Question generation request prepared successfully."

def validate_quiz_settings(
    question_type,
    difficulty,
    question_count
):

    allowed_types = [
        "multiple_choice",
        "true_false",
        "identification"
    ]

    allowed_difficulties = [
        "easy",
        "medium",
        "hard"
    ]

    if question_type not in allowed_types:
        return False, "Invalid question type."

    if difficulty not in allowed_difficulties:
        return False, "Invalid difficulty level."

    if not isinstance(question_count, int) or isinstance(question_count, bool):
        return False, "Question count must be a valid whole number."

    if question_count < 1 or question_count > 50:
        return False, "Question count must be between 1 and 50."

    return True, "Quiz settings are valid."


def validate_generated_questions(questions, question_type, expected_count):

    allowed_types = [
        "multiple_choice",
        "true_false",
        "identification"
    ]

    if question_type not in allowed_types:
        return False, "Invalid question type."

    if not isinstance(expected_count, int) or isinstance(expected_count, bool) or expected_count < 1:
        return False, "Invalid expected question count."

    if not isinstance(questions, list):
        return False, "AI response must be a list of questions."

    if len(questions) != expected_count:
        return False, "Generated question count does not match the requested count."

    question_texts = [
        question.get("question_text", "").strip().lower()
        for question in questions
        if isinstance(question, dict)
    ]

    if len(question_texts) != len(set(question_texts)):
        return False, "Generated questions contain duplicates."

    for question in questions:

        if not isinstance(question, dict):
            return False, "Each question must be in dictionary format."

        if not isinstance(question.get("question_text"), str) or not question["question_text"].strip():
            return False, "A question is missing valid question text."

        if not isinstance(question.get("correct_answer"), str) or not question["correct_answer"].strip():
            return False, "A question is missing a valid correct answer."

        if not isinstance(question.get("explanation"), str) or not question["explanation"].strip():
            return False, "A question is missing a valid explanation."

        choices = question.get("choices", [])

        if question_type == "multiple_choice":

            if not isinstance(choices, list) or len(choices) != 4:
                return False, "Multiple-choice questions must have exactly four choices."

            if not all(isinstance(choice, str) and choice.strip() for choice in choices):
                return False, "All answer choices must contain valid text."

            if len(choices) != len(set(choices)):
                return False, "Answer choices must not contain duplicates."

            if question["correct_answer"] not in choices:
                return False, "The correct answer must match one of the choices."

        elif question_type == "true_false":

            if not isinstance(choices, list):
                return False, "True or False choices must be a list."

            if not all(isinstance(choice, str) for choice in choices):
                return False, "True or False choices must contain text only."

            normalized_choices = [
                choice.lower().strip()
                for choice in choices
            ]

            if len(normalized_choices) != 2 or set(normalized_choices) != {"true", "false"}:
                return False, "True or False questions must have True and False choices."

            if question["correct_answer"].lower().strip() not in ["true", "false"]:
                return False, "True or False questions must have True or False as the answer."

        elif question_type == "identification":

            if not isinstance(choices, list) or choices != []:
                return False, "Identification questions must have an empty choices list."

    return True, "Generated questions passed structural validation."
