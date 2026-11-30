
from django.urls import path
from . import views


urlpatterns = [
    path(
        'upload/',
        views.upload_material,
        name='upload_material'
    ),

    path(
        'my-materials/',
        views.my_materials,
        name='my_materials'
    ),

    path(
        'my-materials/<int:material_id>/',
        views.material_details,
        name='material_details'
    ),

    path(
        'my-materials/<int:material_id>/delete/',
        views.delete_material,
        name='delete_material'
    ),

    path(
        'my-materials/<int:material_id>/download/',
        views.download_material,
        name='download_material'
    ),

    path(
        'my-materials/<int:material_id>/preview/',
        views.preview_material,
        name='preview_material'
    ),
]