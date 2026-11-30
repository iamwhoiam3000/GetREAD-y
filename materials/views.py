
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import FileResponse
from django.http import FileResponse, HttpResponse

from .forms import StudyMaterialForm
from .models import StudyMaterial
from .document_reader import extract_text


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