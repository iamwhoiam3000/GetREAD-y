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

class StudySummary(models.Model):

    material = models.OneToOneField(
        StudyMaterial,
        on_delete=models.CASCADE,
        related_name='summary'
    )

    content = models.TextField()

    generated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Summary - {self.material.title}"

class StudyVisualization(models.Model):

    VISUALIZATION_TYPES = [
        ('3d', 'Realistic 3D Illustration'),
        ('diagram', 'Educational Diagram'),
    ]

    material = models.ForeignKey(
        StudyMaterial,
        on_delete=models.CASCADE,
        related_name='visualizations'
    )

    title = models.CharField(max_length=200)

    visualization_type = models.CharField(
        max_length=20,
        choices=VISUALIZATION_TYPES
    )

    image = models.ImageField(
        upload_to='visualizations/'
    )

    prompt = models.TextField(blank=True)

    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.material.title}"