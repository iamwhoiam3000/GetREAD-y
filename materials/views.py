import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import FileResponse
from django.http import FileResponse, HttpResponse
from django.core.files.base import ContentFile

from .forms import StudyMaterialForm
from .models import StudyMaterial, StudySummary, StudyVisualization
from .visualization_generator import (
    generate_educational_diagram,
    generate_anatomy_diagram,
    detect_visualization_type
)
from quizzes.gemini_service import generate_study_summary
from .document_reader import extract_text

logger = logging.getLogger(__name__)

@login_required
def upload_material(request):

    if request.method == 'POST':

        form = StudyMaterialForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            material = form.save(commit=False)

            # Assign the material to the logged-in student
            material.user = request.user

            # Save the uploaded document first
            material.save()

            try:

                # Extract text from the uploaded document
                text = extract_text(material.file.path)

                # Save extracted text in the database
                material.extracted_text = text
                material.save(
                    update_fields=['extracted_text']
                )

                if text:
                    messages.success(
                        request,
                        "Document uploaded and text extracted successfully!"
                    )

                else:
                    messages.warning(
                        request,
                        "Document uploaded, but no readable text was found. "
                        "It may be a scanned document."
                    )

            except Exception as error:

                messages.error(
                    request,
                    "Document uploaded, but text extraction failed: "
                    + str(error)
                )

            return redirect('my_materials')

    else:

        form = StudyMaterialForm()

    return render(request, 'materials/upload.html', {
        'form': form
    })


@login_required
def my_materials(request):

    materials = StudyMaterial.objects.filter(
        user=request.user
    ).order_by('-uploaded_at')

    return render(request, 'materials/my_materials.html', {
        'materials': materials
    })


@login_required
def material_details(request, material_id):

    material = get_object_or_404(
        StudyMaterial,
        id=material_id,
        user=request.user
    )

    return render(request, 'materials/material_details.html', {
        'material': material
    })


@login_required
def delete_material(request, material_id):

    material = get_object_or_404(
        StudyMaterial,
        id=material_id,
        user=request.user
    )

    if request.method == 'POST':

        # Delete the uploaded file
        material.file.delete(save=False)

        # Delete the material record
        material.delete()

        messages.success(
            request,
            "Study material deleted successfully!"
        )

        return redirect('my_materials')

    return render(request, 'materials/delete_material.html', {
        'material': material
    })


@login_required
def download_material(request, material_id):

    material = get_object_or_404(
        StudyMaterial,
        id=material_id,
        user=request.user
    )

    return FileResponse(
        material.file.open('rb'),
        as_attachment=True,
        filename=material.file.name.split('/')[-1]
    )

@login_required
def preview_material(request, material_id):

    material = get_object_or_404(
        StudyMaterial,
        id=material_id,
        user=request.user
    )

    return FileResponse(
        material.file.open('rb'),
        as_attachment=False,
        filename=material.file.name.split('/')[-1]
    )

@login_required
def generate_material_summary(request, material_id):

    if request.method != 'POST':
        return redirect('material_details', material_id=material_id)

    material = get_object_or_404(
        StudyMaterial,
        id=material_id,
        user=request.user
    )

    # Check whether a summary already exists
    if StudySummary.objects.filter(material=material).exists():
        messages.info(
            request,
            "A study summary already exists for this material."
        )
        return redirect('material_details', material_id=material.id)

    # Check whether extracted text is available
    if not material.extracted_text.strip():
        messages.error(
            request,
            "No readable text is available to summarize."
        )
        return redirect('material_details', material_id=material.id)

    try:

        summary_text = generate_study_summary(
            material.extracted_text
        )

        StudySummary.objects.create(
            material=material,
            content=summary_text
        )

        messages.success(
            request,
            "Your AI study summary was generated successfully!"
        )

    except Exception:
        messages.error(
            request,
            "We couldn't generate your study summary. Please try again later."
        )

    return redirect('material_details', material_id=material.id)


@login_required
def generate_material_visualization(request, material_id):

    if request.method != 'POST':
        return redirect('material_details', material_id=material_id)

    material = get_object_or_404(
        StudyMaterial,
        id=material_id,
        user=request.user
    )

    # A study summary is required
    if not hasattr(material, 'summary'):
        messages.error(
            request,
            "Please generate your AI study summary first."
        )
        return redirect('material_details', material_id=material.id)

    try:

        summary = material.summary.content
        
        visualization_type = detect_visualization_type(
            material.title,
            summary
        )
        
        if visualization_type == "anatomy":
            
            image_buffer = generate_anatomy_diagram(
                material.title,
                summary
            )
            
        else:
            
            image_buffer = generate_educational_diagram(
                material.title,
                summary
            )

        visualization = material.visualizations.first()

        if visualization:
            visualization.image.delete(save=False)

            visualization.title = f"{material.title} - Study Diagram"
            visualization.visualization_type = 'diagram'
            visualization.prompt = "Programmatically generated from the saved study summary."

        else:
            visualization = StudyVisualization(
                material=material,
                title=f"{material.title} - Study Diagram",
                visualization_type='diagram',
                prompt="Programmatically generated from the saved study summary."
            )

        visualization.image.save(
            f"material_{material.id}_diagram.png",
            ContentFile(image_buffer.getvalue()),
            save=True
        )

        messages.success(
            request,
            "Your educational visualization was generated successfully!"
        )

    except Exception:

        logger.exception(
            "Failed to generate visualization for material %s",
            material.id
        )

        messages.error(
            request,
            "We couldn't generate your visualization. Please try again."
        )

    return redirect('material_details', material_id=material.id)