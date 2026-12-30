"""Inspect the canonical AcroForm field tree with pypdf."""

import argparse
import json

from pypdf import PdfReader


def get_full_annotation_field_id(annotation):
    components = []
    while annotation:
        field_name = annotation.get("/T")
        if field_name:
            components.append(field_name)
        annotation = annotation.get("/Parent")
    return ".".join(reversed(components)) if components else None


def make_field_dict(field, field_id):
    field_dict = {"field_id": field_id}
    ft = field.get("/FT")
    if ft == "/Tx":
        field_dict["type"] = "text"
    elif ft == "/Btn":
        field_dict["type"] = "checkbox"
        states = field.get("/_States_", [])
        on_values = [state for state in states if state != "/Off"]
        if on_values:
            field_dict["checked_value"] = on_values[0]
        if "/Off" in states:
            field_dict["unchecked_value"] = "/Off"
        elif len(states) >= 2:
            field_dict["unchecked_value"] = states[1]
    elif ft == "/Ch":
        field_dict["type"] = "choice"
        states = field.get("/_States_", [])
        options = []
        for state in states:
            if isinstance(state, (list, tuple)) and len(state) >= 2:
                options.append({"value": state[0], "text": state[1]})
            else:
                options.append({"value": state, "text": state})
        field_dict["choice_options"] = options
    else:
        field_dict["type"] = f"unknown ({ft})"
    return field_dict


def get_field_info(reader: PdfReader):
    fields = reader.get_fields() or {}

    field_info_by_id = {}
    possible_radio_names = set()

    for field_id, field in fields.items():
        if field.get("/Kids"):
            if field.get("/FT") == "/Btn":
                possible_radio_names.add(field_id)
            continue
        field_info_by_id[field_id] = make_field_dict(field, field_id)

    radio_fields_by_id = {}

    for page_index, page in enumerate(reader.pages):
        annotations = page.get("/Annots", [])
        for ann in annotations:
            ann_obj = ann.get_object() if hasattr(ann, "get_object") else ann
            field_id = get_full_annotation_field_id(ann_obj)
            if field_id in field_info_by_id:
                field_info_by_id[field_id]["page"] = page_index + 1
                rect = ann_obj.get("/Rect")
                field_info_by_id[field_id]["rect"] = (
                    [float(v) for v in rect] if rect is not None else None
                )
            elif field_id in possible_radio_names:
                try:
                    on_values = [v for v in ann_obj["/AP"]["/N"] if v != "/Off"]
                except KeyError:
                    continue
                if len(on_values) == 1:
                    rect = ann_obj.get("/Rect")
                    rect = [float(v) for v in rect] if rect is not None else None
                    if field_id not in radio_fields_by_id:
                        radio_fields_by_id[field_id] = {
                            "field_id": field_id,
                            "type": "radio_group",
                            "page": page_index + 1,
                            "radio_options": [],
                        }
                    radio_fields_by_id[field_id]["radio_options"].append({
                        "value": on_values[0],
                        "rect": rect,
                    })

    fields_with_location = []
    for field_info in field_info_by_id.values():
        if "page" in field_info:
            fields_with_location.append(field_info)
        else:
            print(
                "WARNING: Unable to determine location for field id: "
                f"{field_info.get('field_id')}, ignoring"
            )

    def sort_key(f):
        if "radio_options" in f:
            rect = f["radio_options"][0]["rect"] or [0, 0, 0, 0]
        else:
            rect = f.get("rect") or [0, 0, 0, 0]
        adjusted_position = [-rect[1], rect[0]]
        return [f.get("page"), adjusted_position]

    sorted_fields = fields_with_location + list(radio_fields_by_id.values())
    sorted_fields.sort(key=sort_key)

    return sorted_fields


def write_field_info(pdf_path: str, json_output_path: str):
    reader = PdfReader(pdf_path)
    field_info = get_field_info(reader)
    with open(json_output_path, "w", encoding="utf-8") as f:
        json.dump(field_info, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(field_info)} fields to {json_output_path}")


def main():
    """Parse arguments and write AcroForm field metadata as JSON."""
    parser = argparse.ArgumentParser(
        description="Extract canonical AcroForm field metadata from a PDF."
    )
    parser.add_argument("input_pdf", help="Path to the input PDF")
    parser.add_argument("output_json", help="Path for the output JSON file")
    args = parser.parse_args()
    write_field_info(args.input_pdf, args.output_json)


if __name__ == "__main__":
    main()
