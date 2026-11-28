"""
Schema Builder Utility
Dynamically converts user-provided JSON templates into Strict OpenAI Schemas.
"""

from typing import Dict, Any


def build_schema_from_template(template_json: Dict[str, Any]) -> Dict[str, Any]:
    """
    Dynamically converts a user-provided JSON template into a Strict OpenAI Schema.
    It infers types (String, Boolean, Integer) based on the input values.
    
    Args:
        template_json: Dictionary representing the template structure
        
    Returns:
        OpenAI schema object with inferred types and descriptions
    """
    properties = {}
    required_fields = []

    for key, value in template_json.items():
        required_fields.append(key)
        
        # 1. Infer Type from the Template Value
        if isinstance(value, bool):
            prop_type = "boolean"
            desc = f"Extract boolean value for {key}."
        elif isinstance(value, int):
            prop_type = "integer"
            desc = f"Extract integer value for {key}."
        elif isinstance(value, float):
            prop_type = "number"
            desc = f"Extract numeric value for {key}."
        else:
            prop_type = "string"
            desc = f"Extract text for {key}."

        # 2. Inject Context for Special Forensic Fields
        # This helps the AI understand what these specific fields mean
        if key == "classification":
            desc = "Classify the signature line: 'HANDWRITTEN_SIGNATURE' (wet ink/digital stamp), 'TYPED_TEXT_INVALID' (computer font name), or 'EMPTY'."
        elif key == "confidence_score":
            desc = "0-100 integer representing certainty of the classification."
        elif key == "visual_reasoning":
            desc = "Brief explanation of the visual evidence (e.g., 'Saw computer font', 'Saw wet ink', 'No visible mark')."
        elif key == "isSignaturePresent":
            desc = "True if ANY mark is found (handwritten, digital, or typed); False only if completely blank."

        properties[key] = {
            "type": prop_type,
            "description": desc
        }

    # 3. Construct the Final Schema Payload
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "dynamic_extraction",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": properties,
                "required": required_fields,
                "additionalProperties": False,
            },
        },
    }


def build_flat_schema(template_json: Dict[str, Any]) -> Dict[str, Any]:
    """
    Converts a flat JSON template to a strict OpenAI schema.
    Infers basic types and injects extra context for signature-related keys.
    """
    properties = {}
    required_fields = []

    for key, value in template_json.items():
        required_fields.append(key)

        if isinstance(value, bool):
            prop_type = "boolean"
            desc = f"Extract boolean value for {key}."
        elif isinstance(value, int):
            prop_type = "integer"
            desc = f"Extract integer value for {key}."
        else:
            prop_type = "string"
            desc = f"Extract text for {key}."

        # Context injection for signature-oriented fields
        if "class" in key:
            desc = (
                "Classify line: 'HANDWRITTEN_SIGNATURE', 'DIGITAL_SCRIPT_FONT', "
                "'TYPED_TEXT_INVALID', or 'EMPTY'."
            )
        elif "reason" in key:
            desc = "Brief visual explanation (e.g., 'Saw cursive script font')."
        elif "name" in key and "sign" in key:
            desc = "Extract the name written/typed on the signature line. Leave empty if blank."

        properties[key] = {"type": prop_type, "description": desc}

    return {
        "type": "json_schema",
        "json_schema": {
            "name": "flat_extraction",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": properties,
                "required": required_fields,
                "additionalProperties": False,
            },
        },
    }

