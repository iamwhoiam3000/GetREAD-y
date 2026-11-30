
from django import forms
from .models import StudyMaterial


class StudyMaterialForm(forms.ModelForm):

    class Meta:
        model = StudyMaterial
        fields = ['title', 'file']

    def clean_file(self):
        uploaded_file = self.cleaned_data.get('file')

        # Limit file size to 10 MB
        if uploaded_file and uploaded_file.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                "File size must not exceed 10 MB."
            )

        return uploaded_file
