
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import re
import textwrap


def detect_visualization_type(title, content):

    text = f"{title} {content}".lower()

    if any(word in text for word in [
    "anatomy", "organ", "human body", "muscle",
    "bone", "skeleton", "embryology", "nervous system",
    "lateral plate mesoderm", "somatopleure",
    "splanchnopleure", "mesoderm", "coelom", "embryo"
    ]):
        return "anatomy"

    elif any(word in text for word in [
        "biology", "cell", "photosynthesis", "mitosis",
        "meiosis", "ecosystem", "genetics"
    ]):
        return "biology"

    elif any(word in text for word in [
        "history", "historical", "century", "war",
        "revolution", "civilization", "timeline"
    ]):
        return "history"

    elif any(word in text for word in [
        "programming", "algorithm", "software",
        "database", "computer", "network", "system architecture"
    ]):
        return "computer_science"

    elif any(word in text for word in [
        "chemistry", "molecule", "atom", "chemical",
        "reaction", "compound", "element"
    ]):
        return "chemistry"

    elif any(word in text for word in [
        "mathematics", "equation", "algebra",
        "geometry", "calculus", "formula"
    ]):
        return "mathematics"

    return "general"


def generate_anatomy_diagram(title, content):

    width = 1400
    height = 1000

    image = Image.new(
        "RGB",
        (width, height),
        "#f5f7ff"
    )

    draw = ImageDraw.Draw(image)

    try:
        title_font = ImageFont.truetype("arial.ttf", 34)
        heading_font = ImageFont.truetype("arial.ttf", 25)
        body_font = ImageFont.truetype("arial.ttf", 18)
        small_font = ImageFont.truetype("arial.ttf", 16)

    except OSError:
        title_font = ImageFont.load_default()
        heading_font = ImageFont.load_default()
        body_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    # Extract major Markdown sections
    sections = re.split(
        r"^##\s+",
        content,
        flags=re.MULTILINE
    )

    diagram_sections = []

    for section in sections[1:]:

        lines = section.strip().splitlines()

        if not lines:
            continue

        section_title = lines[0].strip()

        if section_title.lower().startswith("key terms"):
            continue

        concepts = []

        for line in lines[1:]:

            line = line.strip()

            if not line.startswith("*"):
                continue

            match = re.search(
                r"\*\*(.*?)(?::)?\*\*:?\s*(.*)",
                line
            )

            if match:

                concept = match.group(1).strip()
                explanation = match.group(2).strip()

                concepts.append(
                    (concept, explanation)
                )

        if concepts:

            diagram_sections.append({
                "title": section_title,
                "concepts": concepts
            })

    # Calculate canvas height based on the number of sections
    columns = 2
    card_height = 370
    vertical_gap = 30
    start_y = 150
    
    total_rows = (len(diagram_sections) + columns - 1) // columns
    
    height = start_y + (total_rows * (card_height + vertical_gap)) + 100
    
    
    # Create canvas
    image = Image.new(
        "RGB",
        (width, height),
        "#f5f7ff"
    )
    
    draw = ImageDraw.Draw(image)   

    # Main title
    draw.rounded_rectangle(
        (40, 25, 1360, 115),
        radius=22,
        fill="#4f46e5"
    )

    draw.text(
        (75, 48),
        title[:60],
        fill="white",
        font=title_font
    )

    # Display a message if no sections were extracted
    if not diagram_sections:

        draw.text(
            (100, 200),
            "No structured concepts found in this summary.",
            fill="#334155",
            font=heading_font
        )

    else:

        card_width = 630
        card_height = 370
        
        columns = 2
        horizontal_gap = 30
        vertical_gap = 30
        
        start_x = 55
        start_y = 150
        
        card_positions = []
        
        for i in range(len(diagram_sections)):
            
            row = i // columns
            column = i % columns
            
            x = start_x + column * (card_width + horizontal_gap)
            y = start_y + row * (card_height + vertical_gap)
            
            card_positions.append((x, y))

        card_colors = [
            ("#dbeafe", "#2563eb", "#1e3a8a"),
            ("#dcfce7", "#16a34a", "#166534"),
            ("#fef3c7", "#d97706", "#92400e"),
            ("#fce7f3", "#db2777", "#9d174d")
        ]

        for index, section in enumerate(diagram_sections):

            x, y = card_positions[index]

            background, border, heading_color = (
                card_colors[index]
            )

            draw.rounded_rectangle(
                (
                    x,
                    y,
                    x + card_width,
                    y + card_height
                ),
                radius=22,
                fill=background,
                outline=border,
                width=4
            )

            # Section heading
            heading = section["title"][:38]

            draw.text(
                (x + 25, y + 22),
                heading,
                fill=heading_color,
                font=heading_font
            )

            current_y = y + 80

            # Concepts and explanations
            for concept, explanation in section["concepts"]:

                draw.text(
                    (x + 25, current_y),
                    concept[:55],
                    fill=heading_color,
                    font=body_font
                )

                current_y += 28

                wrapped_lines = textwrap.wrap(
                    explanation,
                    width=65
                )

                for wrapped_line in wrapped_lines[:3]:

                    draw.text(
                        (x + 25, current_y),
                        wrapped_line,
                        fill="#334155",
                        font=small_font
                    )

                    current_y += 23

                current_y += 12

                if current_y > y + card_height - 30:
                    break

    # Educational note
    draw.text(
        (55, height - 45),
        "Educational concept diagram based on the saved study summary.",
        fill="#64748b",
        font=small_font
    )

    # Export PNG
    image_buffer = BytesIO()

    image.save(
        image_buffer,
        format="PNG"
    )

    image_buffer.seek(0)

    return image_buffer

def generate_educational_diagram(title, content):
    
    visualization_type = detect_visualization_type(
        title,
        content
    )
    
    print(f"GetREAD-y visualization type: {visualization_type}")

    # Load fonts
    try:
        title_font = ImageFont.truetype("arial.ttf", 38)
        heading_font = ImageFont.truetype("arial.ttf", 27)
        body_font = ImageFont.truetype("arial.ttf", 21)
        small_font = ImageFont.truetype("arial.ttf", 17)
    except OSError:
        title_font = ImageFont.load_default()
        heading_font = ImageFont.load_default()
        body_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    # Extract concepts from the study summary
    concepts = []
    section_title = "Key Concepts"

    for line in content.splitlines():

        line = line.strip()

        if not line:
            continue

        # Capture section headings
        if line.startswith("#"):
            heading = re.sub(r"^#+\s*", "", line)
            heading = heading.replace("**", "").strip()

            if heading and not heading.lower().startswith("study guide"):
                section_title = heading

            continue

        # Capture bullet points
        if line.startswith(("* ", "- ", "• ")):

            text = line[2:].strip()
            text = text.replace("**", "").replace("__", "")

            if ":" in text:
                concept, explanation = text.split(":", 1)
            else:
                concept = text[:65]
                explanation = text[65:]

            concepts.append({
                "title": concept.strip(),
                "description": explanation.strip()
            })

    # Fallback if no bullet points were found
    if not concepts:
        paragraphs = [
            p.strip()
            for p in content.splitlines()
            if p.strip() and not p.strip().startswith("#")
        ]

        for paragraph in paragraphs[:12]:
            concepts.append({
                "title": paragraph[:65],
                "description": paragraph[65:]
            })

    if not concepts:
        raise ValueError("No concepts could be extracted.")

    # Prepare card text and calculate image height
    width = 1200
    card_width = 1040
    card_x = 80
    card_padding = 28
    text_width = 90

    prepared_cards = []
    total_height = 260

    for concept in concepts:

        wrapped = textwrap.wrap(
            concept["description"],
            width=text_width
        )

        if not wrapped:
            wrapped = ["See the study summary for details."]

        card_height = 115 + (len(wrapped) * 31)

        prepared_cards.append({
            "title": concept["title"][:65],
            "lines": wrapped,
            "height": card_height
        })

        total_height += card_height + 65

    height = max(900, total_height + 100)

    image = Image.new(
        "RGB",
        (width, height),
        "#f5f7ff"
    )

    draw = ImageDraw.Draw(image)

    # Main title
    draw.rounded_rectangle(
        (40, 30, 1160, 125),
        radius=22,
        fill="#4f46e5"
    )

    draw.text(
        (75, 55),
        title[:50],
        fill="white",
        font=title_font
    )

    # Section heading
    draw.text(
        (80, 160),
        section_title[:75],
        fill="#1e293b",
        font=heading_font
    )

    y = 220

    # Draw connected concept cards
    for index, card in enumerate(prepared_cards):

        card_height = card["height"]

        draw.rounded_rectangle(
            (
                card_x,
                y,
                card_x + card_width,
                y + card_height
            ),
            radius=20,
            fill="white",
            outline="#c7d2fe",
            width=3
        )

        # Concept heading
        draw.text(
            (card_x + card_padding, y + 22),
            card["title"],
            fill="#4338ca",
            font=heading_font
        )

        # Explanation
        text_y = y + 67

        for line in card["lines"]:

            draw.text(
                (card_x + card_padding, text_y),
                line,
                fill="#334155",
                font=body_font
            )

            text_y += 31

        # Connector arrow to the next concept
        if index < len(prepared_cards) - 1:

            center_x = width // 2
            arrow_y = y + card_height + 12

            draw.line(
                (
                    center_x,
                    arrow_y,
                    center_x,
                    arrow_y + 35
                ),
                fill="#6366f1",
                width=5
            )

            draw.polygon(
                [
                    (center_x - 10, arrow_y + 25),
                    (center_x + 10, arrow_y + 25),
                    (center_x, arrow_y + 40)
                ],
                fill="#6366f1"
            )

        y += card_height + 65

    # Footer
    draw.text(
        (80, height - 55),
        "GETREAD-Y | EDUCATIONAL CONCEPT DIAGRAM",
        fill="#64748b",
        font=small_font
    )

    # Export PNG
    image_buffer = BytesIO()

    image.save(
        image_buffer,
        format="PNG"
    )

    image_buffer.seek(0)

    return image_buffer