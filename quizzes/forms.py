from django import forms
from materials.models import StudyMaterial
from .models import Quiz, PracticeExam


class QuizForm(forms.ModelForm):

    class Meta:
        model = Quiz

        fields = [
            'material',
            'title',
            'question_type',
            'difficulty',
            'question_count',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Enter your quiz title'
            }),

            'question_count': forms.NumberInput(attrs={
                'min': 1,
                'max': 50
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user')

        super().__init__(*args, **kwargs)

        self.fields['material'].queryset = (
            StudyMaterial.objects.filter(user=user)
        )

class PracticeExamForm(forms.ModelForm):

    class Meta:
        model = PracticeExam

        fields = [
            'material',
            'title',
            'question_type',
            'difficulty',
            'question_count',
            'time_limit',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'Enter your exam title'
            }),

            'question_count': forms.NumberInput(attrs={
                'min': 1,
                'max': 100
            }),
        }

    def __init__(self, *args, **kwargs):

        user = kwargs.pop('user')

        super().__init__(*args, **kwargs)

        self.fields['material'].queryset = (
            StudyMaterial.objects.filter(user=user)
        )