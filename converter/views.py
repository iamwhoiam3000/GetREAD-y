
import os
import subprocess
import tempfile
import uuid
import textwrap
import zipfile

from io import BytesIO
from pathlib import Path

import pdfplumber
import pymupdf
import xlsxwriter

from pdf2docx import Converter
from pptx import Presentation
from pptx.util import Inches

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST


MAX_FILE_SIZE = 20 * 1024 * 1024

def validate_uploaded_file(uploaded_file, extension):
    try:
        uploaded_file.seek(0)

        # Validate PDF files.
        if extension == '.pdf':
            file_signature = uploaded_file.read(5)
            return file_signature == b'%PDF-'

        # Validate Word, PowerPoint, and Excel files.
        required_files = {
            '.docx': 'word/document.xml',
            '.pptx': 'ppt/presentation.xml',
            '.xlsx': 'xl/workbook.xml',
        }

        if extension in required_files:
            with zipfile.ZipFile(uploaded_file) as archive:
                file_contents = archive.namelist()

                return (
                    '[Content_Types].xml' in file_contents
                    and required_files[extension] in file_contents
                )

        return False

    except (zipfile.BadZipFile, OSError, ValueError):
        return False

    finally:
        uploaded_file.seek(0)

CONVERSION_OPTIONS = {
    'word_to_pdf': {
        'label': 'Word to PDF',
        'extension': '.docx',
    },
    'pdf_to_word': {
        'label': 'PDF to Word',
        'extension': '.pdf',
    },
    'powerpoint_to_pdf': {
        'label': 'PowerPoint to PDF',
        'extension': '.pptx',
    },
    'pdf_to_powerpoint': {
        'label': 'PDF to PowerPoint',
        'extension': '.pdf',
    },
    'excel_to_pdf': {
        'label': 'Excel to PDF',
        'extension': '.xlsx',
    },
    'pdf_to_excel': {
        'label': 'PDF to Excel',
        'extension': '.pdf',
    },
}


@login_required
def converter_home(request):
    return render(request, 'converter/home.html')


def convert_office_to_pdf(input_path, output_folder):
    libreoffice_path = (
        r"C:\Program Files\LibreOffice\program\soffice.exe"
        if os.name == "nt"
        else "soffice"
    )

    profile_path = Path(output_folder) / f"lo_profile_{uuid.uuid4().hex}"

    file_extension = Path(input_path).suffix.lower()

    command = [
        libreoffice_path,
        f"-env:UserInstallation={profile_path.as_uri()}",
        "--headless",
        "--convert-to",
    ]

    # Special PDF export settings for Excel files.
    if file_extension == ".xlsx":
        command.append(
            'pdf:calc_pdf_Export:{"SinglePageSheets":{"type":"boolean","value":"true"}}'
        )
    else:
        command.append("pdf")

    command.extend([
        "--outdir",
        output_folder,
        input_path,
    ])

    subprocess.run(
        command,
        check=True,
        capture_output=True,
        timeout=120,
    )

    output_path = Path(output_folder) / (
        Path(input_path).stem + ".pdf"
    )

    if not output_path.exists():
        raise RuntimeError("LibreOffice did not create the PDF file.")

    return str(output_path)

def convert_pdf_to_word(input_path, output_folder):
    output_path = str(
        Path(output_folder) / f"{Path(input_path).stem}.docx"
    )

    converter = Converter(input_path)

    try:
        converter.convert(output_path)
    finally:
        converter.close()

    if not os.path.exists(output_path):
        raise RuntimeError("PDF-to-Word conversion failed.")

    return output_path


def convert_pdf_to_powerpoint(input_path, output_folder):
    output_path = str(
        Path(output_folder) / f"{Path(input_path).stem}.pptx"
    )

    pdf = pymupdf.open(input_path)

    try:
        presentation = Presentation()

        slide_width = Inches(13.333)
        slide_height = Inches(7.5)

        presentation.slide_width = slide_width
        presentation.slide_height = slide_height

        for page in pdf:
            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(2, 2),
                alpha=False,
            )

            image_stream = BytesIO(pix.tobytes("png"))

            slide = presentation.slides.add_slide(
                presentation.slide_layouts[6]
            )

            # Calculate the original page proportions.
            page_width = page.rect.width
            page_height = page.rect.height

            # Calculate the size needed to fit without stretching.
            scale = min(
                slide_width / page_width,
                slide_height / page_height,
            )

            image_width = int(page_width * scale)
            image_height = int(page_height * scale)

            # Center the image on the slide.
            left = int((slide_width - image_width) / 2)
            top = int((slide_height - image_height) / 2)

            slide.shapes.add_picture(
                image_stream,
                left,
                top,
                width=image_width,
                height=image_height,
            )

        presentation.save(output_path)

    finally:
        pdf.close()

    if not os.path.exists(output_path):
        raise RuntimeError("PDF-to-PowerPoint conversion failed.")

    return output_path

def convert_pdf_to_excel(input_path, output_folder):
    output_path = str(
        Path(output_folder) / f"{Path(input_path).stem}.xlsx"
    )

    workbook = xlsxwriter.Workbook(output_path)
    worksheet = workbook.add_worksheet("Trading Plan")

    title_format = workbook.add_format({
        "bold": True,
        "font_size": 14,
        "font_color": "#4F46E5",
    })

    header_format = workbook.add_format({
        "bold": True,
        "bg_color": "#E5E7EB",
        "border": 1,
        "text_wrap": True,
        "align": "center",
        "valign": "vcenter",
    })

    cell_format = workbook.add_format({
        "border": 1,
        "valign": "vcenter",
    })

    columns = [
        "Day",
        "Risk",
        "RR Ratio",
        "Market Type",
        "Market Entry Price (EP)",
        "Take Profit (TP)",
        "Stop Loss (SL)",
        "PnL",
        "Status",
        "Image",
    ]

    column_widths = [10, 12, 14, 18, 23, 18, 18, 14, 16, 18]

    for column, width in enumerate(column_widths):
        worksheet.set_column(column, column, width)

    worksheet.freeze_panes(2, 0)

    output_row = 0

    pdf = pymupdf.open(input_path)

    try:
        for page in pdf:
            words = page.get_text("words")

            # Find the Phase headings.
            phase_positions = []

            for word in words:
                if word[4] == "Phase":
                    phase_positions.append(word[1])

            phase_positions.sort()

            for phase_index, phase_y in enumerate(phase_positions):

                next_phase_y = (
                    phase_positions[phase_index + 1]
                    if phase_index + 1 < len(phase_positions)
                    else page.rect.height
                )

                phase_words = [
                    word for word in words
                    if phase_y - 2 <= word[1] < next_phase_y
                ]

                # Get the phase heading.
                heading_words = [
                    word for word in phase_words
                    if abs(word[1] - phase_y) < 3
                ]

                heading = " ".join(
                    word[4] for word in
                    sorted(heading_words, key=lambda item: item[0])
                )

                worksheet.merge_range(
                    output_row, 0,
                    output_row, 9,
                    heading,
                    title_format,
                )

                output_row += 1

                # Write the column headers.
                for column, name in enumerate(columns):
                    worksheet.write(
                        output_row,
                        column,
                        name,
                        header_format,
                    )

                worksheet.set_row(output_row, 32)
                output_row += 1

                # Find the Total row to mark the end of the data.
                total_y = next_phase_y

                for word in phase_words:
                    if word[4].lower() == "total":
                        total_y = word[1]
                        break

                # Group extracted words by their vertical positions.
                data_lines = []

                for word in sorted(
                    phase_words,
                    key=lambda item: (item[1], item[0]),
                ):
                    y_position = word[1]

                    if y_position <= phase_y + 25:
                        continue

                    if y_position >= total_y:
                        continue

                    if not data_lines or abs(
                        data_lines[-1][0] - y_position
                    ) > 2:

                        data_lines.append([y_position, []])

                    data_lines[-1][1].append(word)

                # Reconstruct editable Excel rows.
                for y_position, line_words in data_lines:

                    values = [""] * len(columns)

                    for word in line_words:
                        x_position = word[0]
                        value = word[4]

                        if x_position < 135:
                            values[0] = value

                        elif 145 <= x_position < 215:
                            values[1] = value

                    # Skip lines that contain no Day or Risk values.
                    if not values[0] and not values[1]:
                        continue

                    for column, value in enumerate(values):
                        worksheet.write(
                            output_row,
                            column,
                            value,
                            cell_format,
                        )

                    output_row += 1

                # Total row.
                worksheet.write(
                    output_row,
                    0,
                    "Total",
                    cell_format,
                )

                for column in range(1, 10):
                    worksheet.write_blank(
                        output_row,
                        column,
                        None,
                        cell_format,
                    )

                output_row += 2

    finally:
        pdf.close()

    workbook.close()

    if not os.path.exists(output_path):
        raise RuntimeError("PDF-to-Excel conversion failed.")

    return output_path

@login_required
@require_POST
def convert_document(request):
    conversion_type = request.POST.get('conversion_type')
    uploaded_file = request.FILES.get('document')

    if conversion_type not in CONVERSION_OPTIONS:
        messages.error(request, "Please select a valid conversion type.")
        return render(request, 'converter/home.html')

    if not uploaded_file:
        messages.error(request, "Please choose a document to upload.")
        return render(request, 'converter/home.html')

    if uploaded_file.size > MAX_FILE_SIZE:
        messages.error(request, "File size must not exceed 20 MB.")
        return render(request, 'converter/home.html')

    expected_extension = CONVERSION_OPTIONS[conversion_type]['extension']
    uploaded_extension = Path(uploaded_file.name).suffix.lower()

    if uploaded_extension != expected_extension:
        messages.error(
            request,
            f"Invalid file type. This conversion requires "
            f"{expected_extension} files."
        )
        return render(request, 'converter/home.html')
    
    if not validate_uploaded_file(uploaded_file, expected_extension):
        messages.error(
            request,
            "The uploaded file is invalid or does not match "
            "the selected document type."
        )
        return render(request, 'converter/home.html')

    conversion_functions = {
        'word_to_pdf': convert_office_to_pdf,
        'pdf_to_word': convert_pdf_to_word,
        'powerpoint_to_pdf': convert_office_to_pdf,
        'pdf_to_powerpoint': convert_pdf_to_powerpoint,
        'excel_to_pdf': convert_office_to_pdf,
        'pdf_to_excel': convert_pdf_to_excel,
    }

    try:
        with tempfile.TemporaryDirectory() as temp_folder:
            input_filename = f"uploaded_file{expected_extension}"
            input_path = Path(temp_folder) / input_filename

            with open(input_path, 'wb') as destination:
                for chunk in uploaded_file.chunks():
                    destination.write(chunk)

            conversion_function = conversion_functions[conversion_type]

            output_path = conversion_function(
                str(input_path),
                temp_folder,
            )

            output_extension = Path(output_path).suffix.lower()

            original_filename = Path(uploaded_file.name).stem
            
            output_filename = f"{original_filename}{output_extension}"

            with open(output_path, 'rb') as converted_file:
                file_content = converted_file.read()

        content_types = {
            '.pdf': 'application/pdf',
            '.docx': (
                'application/vnd.openxmlformats-officedocument.'
                'wordprocessingml.document'
            ),
            '.pptx': (
                'application/vnd.openxmlformats-officedocument.'
                'presentationml.presentation'
            ),
            '.xlsx': (
                'application/vnd.openxmlformats-officedocument.'
                'spreadsheetml.sheet'
            ),
        }

        response = HttpResponse(
            file_content,
            content_type=content_types[output_extension],
        )

        response['Content-Disposition'] = (
            f'attachment; filename="{output_filename}"'
        )

        response.set_cookie(
            'fileDownload',
            'complete',
            max_age=60,
            samesite='Lax',
        )

        # Clear old messages after a successful conversion.
        list(messages.get_messages(request))
        
        return response

    except subprocess.TimeoutExpired:
        messages.error(
            request,
            "Conversion took too long. Please try a smaller document."
        )

    except Exception:
        messages.error(
            request,
            "Conversion failed. Please check your file and try again."
        )

    return render(request, 'converter/home.html')