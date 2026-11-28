"""
OpenAI Service
Handles all interactions with the OpenAI API for document extraction.
"""

import base64
import json
from typing import Dict, Any
from openai import OpenAI

from ..config import settings
from ..utils.schema_builder import build_schema_from_template, build_flat_schema


class OpenAIService:
    """Service for interacting with OpenAI API"""
    
    def __init__(self):
        """Initialize OpenAI client"""
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    def _get_extraction_prompt(self) -> str:
        """
        Returns the system prompt for document extraction.
        Contains forensic signature detection rules.
        """
        return """
You are an expert form-extraction assistant. OBJECTIVE: Fill the provided JSON template with values copied *exactly* from the accompanying real-estate form image.

RULES:

1. JSON Integrity
Do not add, delete, or rename keys.
String fields: copy visible text exactly or "" when truly blank.
Boolean fields: only true or false.
Preserve the template order.

2. Processing Order
Process JSON keys one by one in the exact order they appear.
For each key: scan the entire page(s), extract the value, then move on.

3. Signatures & Initials Detection:
A signature/initial is considered present for a party when any of the following are found inside or touching the designated zone.

3.1 Genuine Handwriting Detection
Mark true when you find human-like handwriting exhibiting: non-uniform stroke thickness, natural curves/angles unlike printed text, ≥ 3% pixel-change inside the zone.

3.2 Digital Signature or Digital Initial Block
Mark true when: DocuSign / Dotloop / Adobe Sign / DigiSign blocks, Digital "Signed by…" certificate, or Typed initials rendered by an e-sign provider.

3.3 Typed Keyboard Initials
Mark true when alphabetic characters appear inside the initials area even without handwriting (e.g., "AB", "J", "N/A").

3.4 Boundary-less Initials
If no printed boundary exists, infer the initials zone based on text context.

3.5 Template-Mark Protection
A mark must NOT be counted as initials if it is identical to other decorative printed marks.

3.6 Position Rules
A mark counts only when inside parentheses, touching the boundary, or inside a printed box.

3.7 Final Boolean
If any condition from 3.1-3.4 is satisfied AND 3.5 does not exclude it, then {party}_Initial_Present = true.

4. Checkbox Rules
A checkbox is true when tick, cross, checkmark, scribble, or filled pixel cluster appears inside.

5. Form-Version Date
Search top/bottom 10% of pages. Copy exactly.

6. Placeholder Cleanup
Ignore placeholders like $______, (sample), "N/A", --.

7. Output
Return only the completed JSON object.

8. SPECIAL INSTRUCTION FOR FORENSIC FIELDS
For fields named 'classification', 'confidence_score', 'visual_reasoning', and 'isSignaturePresent', apply these specific rules to the MAIN SIGNATURE LINE:

- classification: Return "HANDWRITTEN_SIGNATURE" (wet ink/digital stamp), "TYPED_TEXT_INVALID" (computer font name), or "EMPTY".
- confidence_score: Return Integer 0-100.
- visual_reasoning: Explain the visual evidence.
- isSignaturePresent: Return TRUE if classification is HANDWRITTEN_SIGNATURE or TYPED_TEXT_INVALID. Return FALSE only if classification is EMPTY.
        """
    
    def extract_data(self, image_path: str, template: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract structured data from an image using OpenAI's vision model.
        
        Args:
            image_path: Path to the image file
            template: JSON template defining the structure to extract
            
        Returns:
            Extracted data as a dictionary
        """
        # Encode image to base64
        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode('utf-8')
        
        # Generate dynamic schema from template
        dynamic_schema = build_schema_from_template(template)
        
        # Get system prompt
        system_prompt = self._get_extraction_prompt()
        
        # Call OpenAI API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Extract data using the provided JSON schema."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            response_format=dynamic_schema,
            temperature=0.0
        )
        
        # Parse and return response
        return json.loads(response.choices[0].message.content)

    def _get_signature_prompt(self) -> str:
        """Return system prompt specialized for signature-line extraction and classification."""
        return """
You are an expert form-extraction assistant. OBJECTIVE: Fill the provided JSON template with values copied *exactly* from the accompanying real-estate form image.

RULES:

1. JSON Integrity
Do not add, delete, or rename keys.
String fields: copy visible text exactly or "" when truly blank.
Boolean fields: only true or false.
Preserve the template order.

2. Processing Order
Process JSON keys one by one in the exact order they appear.

3. Signatures & Initials Detection (General Page Marks):
A signature/initial is considered present for a party when any of the following are found inside or touching the designated zone:
3.1 Genuine Handwriting Detection (non-uniform stroke thickness).
3.2 Digital Signature/Initial Block (DocuSign/Dotloop blocks).
3.3 Typed Keyboard Initials (e.g., "AB" in a box).
3.4 Boundary-less Initials (Inferred zones).
3.5 Template-Mark Protection (Ignore decorative filler).
3.6 Position Rules (Must be inside parentheses/box).
3.7 Final Boolean: If condition met, {party}_Initial_Present = true.

4. Checkbox Rules
True if tick, cross, checkmark, scribble, or filled pixel cluster appears.

5. Form-Version Date
Search top/bottom 10%. Copy exactly.

6. Placeholder Cleanup
Ignore placeholders like $______, (sample), "N/A", --.

7. Output
Return only the completed JSON object.

8. SPECIFIC SIGNATURE LINE VERIFICATION (For 'sign_class', 'sign_name' fields)
Distinguish between valid styles and invalid typing:
- "HANDWRITTEN_SIGNATURE": wet ink, messy scribbles, variable pen pressure.
- "DIGITAL_SCRIPT_FONT": computer font designed to LOOK like handwriting (cursive, uniform).
- "TYPED_TEXT_INVALID": standard document fonts used to type a name (invalid for signatures).
- "EMPTY": blank line.

IF 'EMPTY': Set the corresponding 'name' field to "" (empty string).
IF 'HANDWRITTEN' or 'DIGITAL_SCRIPT' or 'TYPED': Extract the visible name into the 'name' field.
        """

    def extract_signature_data(self, image_path: str, template: Dict[str, Any]) -> Dict[str, Any]:
        """Extract signature-line specific data using a flat schema."""
        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode("utf-8")

        dynamic_schema = build_flat_schema(template)
        system_prompt = self._get_signature_prompt()

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Extract data using the provided JSON schema."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": "high",
                            },
                        },
                    ],
                },
            ],
            response_format=dynamic_schema,
            temperature=0.0,
        )

        return json.loads(response.choices[0].message.content)

    def extract_all_fields_with_coordinates(self, image_path: str) -> Dict[str, Any]:
        """
        Extract ALL fields from image with bounding box coordinates
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary with fields and their coordinates
        """
        from ..prompts.comparison_prompt import get_extraction_prompt
        
        # Encode image to base64
        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode('utf-8')
        
        # Get extraction prompt
        system_prompt = get_extraction_prompt()
        
        # Call OpenAI API for extraction with coordinates
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Extract all fields with their coordinates from this document."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            temperature=0.1
        )
        
        # Parse response
        try:
            return json.loads(response.choices[0].message.content)
        except json.JSONDecodeError:
            # Fallback to extracting JSON from response
            content = response.choices[0].message.content
            # Try to extract JSON from markdown code blocks
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
                return json.loads(json_str)
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()
                return json.loads(json_str)
            return {"fields": []}
    
    def extract_page_summary(self, image_path: str) -> Dict[str, Any]:
        """
        Generate content summary for page matching
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Page summary dictionary
        """
        from ..prompts.comparison_prompt import get_page_summary_prompt
        
        # Encode image to base64
        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode('utf-8')
        
        # Get summary prompt
        system_prompt = get_page_summary_prompt()
        
        # Call OpenAI API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Analyze this document page and provide a content summary."},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                                "detail": "low"  # Use low detail for faster processing
                            }
                        }
                    ]
                }
            ],
            temperature=0.3
        )
        
        # Parse response
        try:
            return json.loads(response.choices[0].message.content)
        except json.JSONDecodeError:
            content = response.choices[0].message.content
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
                return json.loads(json_str)
            return {
                "document_type": "unknown",
                "summary": content[:200],
                "key_entities": [],
                "main_topics": [],
                "identifying_features": []
            }
    
    def explain_difference(self, field_name: str, main_value: str, reference_value: str,
                          main_coords: Dict, ref_coords: Dict) -> Dict[str, Any]:
        """
        Generate AI explanation for field value difference
        
        Args:
            field_name: Name of the field
            main_value: Value from main PDF
            reference_value: Value from reference PDF
            main_coords: Coordinates from main PDF
            ref_coords: Coordinates from reference PDF
            
        Returns:
            Explanation dictionary
        """
        from ..prompts.comparison_prompt import get_difference_explanation_prompt
        
        # Get explanation prompt
        prompt = get_difference_explanation_prompt(
            field_name, main_value, reference_value, main_coords, ref_coords
        )
        
        # Call OpenAI API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a document comparison expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        
        # Parse response
        try:
            return json.loads(response.choices[0].message.content)
        except json.JSONDecodeError:
            content = response.choices[0].message.content
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
                return json.loads(json_str)
            return {
                "are_semantically_same": False,
                "difference_type": "unknown",
                "position_significant": False,
                "severity": "MEDIUM",
                "explanation": content[:200]
            }
    
    def analyze_layout_difference(self, main_fields: Dict, ref_fields: Dict) -> Dict[str, Any]:
        """
        Analyze overall layout similarity between documents
        
        Args:
            main_fields: Field coordinates from main PDF
            ref_fields: Field coordinates from reference PDF
            
        Returns:
            Layout analysis dictionary
        """
        from ..prompts.comparison_prompt import get_layout_analysis_prompt
        
        # Prepare data summary
        summary = {
            "main_field_count": len(main_fields),
            "reference_field_count": len(ref_fields),
            "common_fields": list(set(main_fields.keys()) & set(ref_fields.keys())),
            "main_only_fields": list(set(main_fields.keys()) - set(ref_fields.keys())),
            "reference_only_fields": list(set(ref_fields.keys()) - set(main_fields.keys()))
        }
        
        # Get layout analysis prompt
        system_prompt = get_layout_analysis_prompt()
        
        # Call OpenAI API
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Analyze layout similarity based on this data:\n{json.dumps(summary, indent=2)}"}
            ],
            temperature=0.2
        )
        
        # Parse response
        try:
            return json.loads(response.choices[0].message.content)
        except json.JSONDecodeError:
            # Return basic analysis
            return {
                "layout_similarity_score": 0.5,
                "similar_structure": len(summary["common_fields"]) > 0,
                "fields_in_similar_positions": len(summary["common_fields"]),
                "fields_in_different_positions": 0,
                "missing_in_reference": summary["main_only_fields"],
                "extra_in_reference": summary["reference_only_fields"],
                "position_notes": "Could not analyze layout in detail"
            }
    
    def compare_two_pages(self, main_page_image: str, validate_page_image: str) -> Dict[str, Any]:
        """
        Simple page-to-page comparison using OpenAI Vision
        
        Args:
            main_page_image: Path to main/reference page image
            validate_page_image: Path to validation page image
            
        Returns:
            Dictionary with validation result: {valid: bool, differences: list, reason: str}
        """
        # Encode both images to base64
        with open(main_page_image, "rb") as f:
            main_base64 = base64.b64encode(f.read()).decode('utf-8')
        
        with open(validate_page_image, "rb") as f:
            validate_base64 = base64.b64encode(f.read()).decode('utf-8')
        
        # Simple comparison prompt
        prompt = """You are comparing two document pages to validate if they match.

Compare these two pages and check:
1. **Text Content** - Are all text elements identical? (Check headers, body text, labels, values)
2. **Layout & Alignment** - Are elements in the same positions?
3. **Visual Appearance** - Do they look the same?

Return your response in this EXACT JSON format:
{
  "valid": true or false,
  "differences": ["list of specific differences if any"],
  "reason": "Brief explanation of validation result"
}

Rules:
- If pages are IDENTICAL in content, layout, and appearance, return valid=true
- If ANY difference exists (text, position, formatting), return valid=false with specific details
- Be specific about what differs (e.g., "Header text differs: 'Invoice' vs 'Receipt'")
- Mention alignment issues if elements are in different positions
"""
        
        # Call OpenAI API with both images
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a document validation expert."},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "text", "text": "**Main/Reference Page:**"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{main_base64}",
                                "detail": "high"
                            }
                        },
                        {"type": "text", "text": "**Validation Page:**"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{validate_base64}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            temperature=0.1
        )
        
        # Parse response
        try:
            result = json.loads(response.choices[0].message.content)
            # Ensure required fields exist
            if "valid" not in result:
                result["valid"] = False
            if "differences" not in result:
                result["differences"] = []
            if "reason" not in result:
                result["reason"] = "Could not determine validation result"
            return result
        except json.JSONDecodeError:
            content = response.choices[0].message.content
            # Try to extract JSON from markdown
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
                return json.loads(json_str)
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()
                return json.loads(json_str)
            # Fallback response
            return {
                "valid": False,
                "differences": ["Could not parse comparison result"],
                "reason": content[:200] if content else "Comparison failed"
            }

