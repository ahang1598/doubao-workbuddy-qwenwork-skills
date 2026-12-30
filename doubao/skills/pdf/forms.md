**CRITICAL: You MUST complete these steps in order. Do not skip ahead to writing code.**

The bundled rendering script uses `pypdfium2`, structure extraction uses `pdfplumber`, AcroForm inspection and filling use `pypdf`, and non-interactive form filling overlays text into page content using `reportlab` + `pypdf` (with automatic built-in CID font support for CJK text).

If you need to fill out a PDF form, run
`python scripts/extract_form_field_info.py <input.pdf> <field_info.json>`.
Use the "Fillable fields" path when the output contains fields; otherwise use
the "Non-fillable fields" path.

# Fillable fields

If the PDF has fillable form fields:
- Use the generated `field_info.json`, whose fields follow this schema:
```text
[
  {
    "field_id": (unique ID for the field),
    "page": (page number, 1-based),
    "rect": ([left, bottom, right, top] bounding box in raw PDF/AcroForm coordinates returned by pypdf; the origin is at the bottom-left and y increases upward),
    "type": ("text", "checkbox", "radio_group", or "choice")
  },
  // Checkboxes have "checked_value" and "unchecked_value" properties:
  {
    "field_id": (unique ID for the field),
    "page": (page number, 1-based),
    "type": "checkbox",
    "checked_value": (value to check the checkbox),
    "unchecked_value": (value to uncheck the checkbox)
  },
  // Radio groups have a "radio_options" list with the possible choices:
  {
    "field_id": (unique ID for the field),
    "page": (page number, 1-based),
    "type": "radio_group",
    "radio_options": [
      {
        "value": (value to select this radio option),
        "rect": (bounding box for the radio button)
      }
    ]
  },
  // Choice fields have a "choice_options" list with the possible choices:
  {
    "field_id": (unique ID for the field),
    "page": (page number, 1-based),
    "type": "choice",
    "choice_options": [
      {
        "value": (export value to select this option),
        "text": (display text of the option)
      }
    ]
  }
]
```
- Match fields using `field_info.json` and extracted page text/structure (`extract_form_structure.py`). Only when field IDs and text labels are still ambiguous, render the relevant pages with `python scripts/convert_pdf_to_images.py <file.pdf> <output_directory> --pages <spec>` to inspect them visually (converting raw bottom-left PDF/AcroForm coordinates to top-left image coordinates).
- Create a `field_values.json` file with the values to be entered for each field:
```json
[
  {
    "field_id": "last_name",
    "description": "The user's last name",
    "page": 1,
    "value": "Simpson"
  },
  {
    "field_id": "Checkbox12",
    "description": "Checkbox to be checked if the user is 18 or over",
    "page": 1,
    "value": "/On"
  }
]
```
Each `field_id` and `page` must match `field_info.json`. For checkboxes, use the extracted `checked_value` or `unchecked_value`; for radio groups, use one of the extracted `radio_options[].value` values; for choice fields, use `choice_options[].value`.
- Run `fill_fillable_fields.py` from this file's directory to create a filled-in PDF:
`python scripts/fill_fillable_fields.py <input.pdf> <field_values.json> <output.pdf>`
The script writes the supplied field values directly.

# Non-fillable fields

If the PDF does not have fillable form fields, overlay text into the page content. First try to extract coordinates from the PDF structure (more accurate), then fall back to visual estimation if needed.

## Step 1: Try Structure Extraction First

Run this script to extract text labels, lines, and checkboxes with exact top-left PDF coordinates:
`python scripts/extract_form_structure.py <input.pdf> form_structure.json`

This creates a JSON file containing:
- **labels**: Every text element with exact coordinates (`x0`, `top`, `x1`, `bottom` in PDF points)
- **lines**: Horizontal lines that define row boundaries
- **checkboxes**: Small square rectangles that are checkboxes (with center coordinates)
- **row_boundaries**: Row top/bottom positions calculated from horizontal lines

If `form_structure.json` has meaningful labels that correspond to form fields, use **Approach A: Structure-Based Coordinates**. If the PDF is scanned or image-based and has few or no labels, use **Approach B: Visual Estimation**.

---

## Approach A: Structure-Based Coordinates (Preferred)

Use this when `extract_form_structure.py` found text labels in the PDF.

### A.1: Analyze the Structure

Read `form_structure.json` and identify:

1. **Label groups**: Adjacent text elements that form a single label (e.g., "Last" + "Name")
2. **Row structure**: Labels with similar `top` values are in the same row
3. **Field columns**: Entry areas start after label ends (`x0 = label.x1 + gap`)
4. **Checkboxes**: Use the checkbox coordinates directly from the structure

**Coordinate system**: Top-left origin in PDF points (`y` increases downward). In the JSON, `top` is the upper edge and `bottom` is the lower edge, so `top < bottom`.

### A.2: Create fields.json with PDF Page Coordinates

For each field, calculate entry coordinates from the extracted structure:

**Text fields:**
- `entry x0 = label.x1 + 5` (small gap after label)
- `entry x1 = next label's x0`, or row boundary
- `entry top = label.top`
- `entry bottom = row boundary line below`, or `label.bottom + row_height`

**Checkboxes:**
- Use the checkbox rectangle coordinates directly from `form_structure.json`
- `entry_bounding_box = [checkbox.x0, checkbox.top, checkbox.x1, checkbox.bottom]`

Create `fields.json` using `pdf_width` and `pdf_height` (these keys signal top-left PDF point coordinates to the fill script):
```json
{
  "pages": [
    {"page_number": 1, "pdf_width": 612, "pdf_height": 792}
  ],
  "form_fields": [
    {
      "page_number": 1,
      "description": "Last name entry field",
      "field_label": "Last Name",
      "label_bounding_box": [43, 63, 87, 73],
      "entry_bounding_box": [92, 63, 260, 79],
      "entry_text": {"text": "Smith", "font_size": 10}
    },
    {
      "page_number": 1,
      "description": "US Citizen Yes checkbox",
      "field_label": "Yes",
      "label_bounding_box": [260, 200, 280, 210],
      "entry_bounding_box": [285, 197, 292, 205],
      "entry_text": {"text": "X"}
    }
  ]
}
```

**Important**: Use `pdf_width`/`pdf_height` and the top-left coordinates directly from `form_structure.json`. For CJK text, the fill script automatically uses ReportLab's built-in `STSong-Light` CID font to keep the output compact; pass an optional `font_path` (a `.ttf` file) inside `entry_text` only when a specific custom font is required.

---

## Approach B: Visual Estimation (Fallback)

Use this when the PDF is scanned or image-based and structure extraction found no usable text labels (e.g., all text shows as "(cid:X)" patterns).

### B.1: Convert PDF to Images

`python scripts/convert_pdf_to_images.py <input.pdf> <images_dir/>`

### B.2: Initial Field Identification

Examine each page image to identify form sections and get **rough estimates** of field locations:
- Form field labels and their approximate positions
- Entry areas (lines, boxes, or blank spaces for text input)
- Checkboxes and their approximate locations

### B.3: Zoom Refinement (When Needed)

When field boundaries are dense or unclear on the full-page image, crop a region around the estimated position (grouping nearby fields into a single crop when possible) to refine coordinates.

**Create a zoomed crop using the bundled Pillow script:**
```bash
python scripts/crop_image.py <page_image> <crop_output.png> <left> <top> <right> <bottom>
```

Where:
- `<left>, <top>` = top-left corner of the crop region
- `<right>, <bottom>` = bottom-right corner of the crop region
- Add about 50 pixels of padding around the estimated field when possible

**Convert crop coordinates back to full image coordinates:**
- `full_x = crop_x + crop_offset_x`
- `full_y = crop_y + crop_offset_y`

### B.4: Create fields.json with Image Coordinates

Create `fields.json` using `image_width` and `image_height` (signals rendered image pixel coordinates):
```json
{
  "pages": [
    {"page_number": 1, "image_width": 773, "image_height": 1000}
  ],
  "form_fields": [
    {
      "page_number": 1,
      "description": "Last name entry field",
      "field_label": "Last Name",
      "label_bounding_box": [120, 175, 242, 198],
      "entry_bounding_box": [255, 175, 720, 218],
      "entry_text": {"text": "Smith", "font_size": 10}
    }
  ]
}
```

---

## Step 2: Fill the Form

The fill script auto-detects the coordinate system and handles CropBox origin, page rotation, and CJK fonts:
`python scripts/fill_pdf_form_with_annotations.py <input.pdf> fields.json <output.pdf>`
