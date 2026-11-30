
import os

from pypdf import PdfReader
from docx import Document
from pptx import Presentation


def extract_text(file_path):

    # Get the file extension
    extension = os.path.splitext(file_path)[1].lower()

    extracted_text = []

    # Read PDF files
    if extension == '.pdf':

        reader = PdfReader(file_path)

        for page in reader.pages:

            text = page.extract_text()

            if text:
                extracted_text.append(text)

    # Read Word documents
    elif extension == '.docx':

        document = Document(file_path)

        for paragraph in document.paragraphs:

            if paragraph.text.strip():
                extracted_text.append(paragraph.text)

        # Also read tables inside the Word document
        for table in document.tables:

            for row in table.rows:

                row_text = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                extracted_text.append(
                    ' | '.join(row_text)
                )

    # Read PowerPoint presentations
    elif extension == '.pptx':

        presentation = Presentation(file_path)

        for slide_number, slide in enumerate(
            presentation.slides, start=1
        ):

            extracted_text.append(
                f"Slide {slide_number}"
            )

            for shape in slide.shapes:

                if shape.has_text_frame:

                    if shape.text.strip():
                        extracted_text.append(shape.text)

                if shape.has_table:

                    for row in shape.table.rows:

                        row_text = [
                            cell.text.strip()
                            for cell in row.cells
                        ]

                        extracted_text.append(
                            ' | '.join(row_text)
                        )

    else:

        raise ValueError(
            "Unsupported document format."
        )

    # Combine all extracted text
    return '\n'.join(extracted_text).strip()
