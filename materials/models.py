from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator


class StudyMaterial(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='study_materials'
    )

    title = models.CharField(max_length=200)

    file = models.FileField(
        upload_to='materials/',
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'docx', 'pptx']
            )
        ]
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    # Stores text extracted from the document
    extracted_text = models.TextField(blank=True)

    def __str__(self):
        return self.title
