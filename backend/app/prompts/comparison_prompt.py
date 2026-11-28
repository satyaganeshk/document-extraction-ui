"""
AI Prompts for PDF Comparison with Alignment
"""

EXTRACT_WITH_COORDINATES_PROMPT = """
You are an expert document data extraction assistant.

OBJECTIVE:
Extract ALL visible fields from this document image with their exact positions.

INSTRUCTIONS:
1. Identify every data field in the document (forms, tables, text blocks)
2. For each field, extract:
   - Field name (descriptive, e.g., "invoice_number", "customer_name")
   - Field value (exact text as shown)
   - Bounding box coordinates: {x, y, width, height} in pixels from top-left origin

3. Include ALL fields: dates, names, addresses, amounts, checkboxes, signatures, etc.

4. For coordinates:
   - x: distance from left edge
   - y: distance from top edge
   - width: field width in pixels
   - height: field height in pixels

OUTPUT FORMAT:
Return ONLY a JSON object with this structure:
{
  "fields": [
    {
      "field_name": "invoice_number",
      "value": "INV-2024-001",
      "coordinates": {"x": 120, "y": 45, "width": 100, "height": 20}
    },
    {
      "field_name": "invoice_date",
      "value": "2024-12-01",
      "coordinates": {"x": 120, "y": 75, "width": 80, "height": 20}
    }
  ]
}

IMPORTANT:
- Be thorough - extract every visible field
- Use consistent, descriptive field names
- Provide accurate coordinates for alignment analysis
- If a field is empty/blank, include it with empty value ""
"""

PAGE_SUMMARY_PROMPT = """
You are a document analysis expert.

OBJECTIVE:
Analyze this document page and create a content fingerprint for matching.

INSTRUCTIONS:
1. Identify the document type
2. Extract key identifying information
3. Summarize main content
4. List primary entities/data points

OUTPUT FORMAT:
Return ONLY a JSON object:
{
  "document_type": "invoice|contract|form|letter|report|other",
  "summary": "Brief 2-3 sentence description of page content",
  "key_entities": ["Company Name", "Person Name", "Date", "Amount"],
  "main_topics": ["topic1", "topic2"],
  "identifying_features": ["Unique identifiers that distinguish this page"]
}

IMPORTANT:
- Be concise but specific
- Focus on content that distinguishes this page from others
- Include unique identifiers (invoice numbers, contract IDs, etc.)
"""

EXPLAIN_DIFFERENCE_PROMPT = """
You are a document comparison expert.

OBJECTIVE:
Explain the difference between two field values from compared documents.

CONTEXT:
Main PDF Field: {field_name}
Main Value: {main_value}
Main Position: {main_coordinates}

Reference PDF Field: {field_name}
Reference Value: {reference_value}
Reference Position: {reference_coordinates}

INSTRUCTIONS:
Analyze and explain:
1. Are the values semantically the same despite differences?
2. What type of difference is this?
   - Format difference (e.g., date format, currency symbol)
   - Typo or minor variation
   - Actual content difference
   - Missing/extra data
3. Is the position difference significant?
4. What is the severity?
   - LOW: Format differences, minor position shifts, semantically equivalent
   - MEDIUM: Typos, significant position changes, partially different
   - HIGH: Completely different values, missing critical data

OUTPUT FORMAT:
Return ONLY a JSON object:
{
  "are_semantically_same": true/false,
  "difference_type": "format|typo|content|missing",
  "position_significant": true/false,
  "severity": "LOW|MEDIUM|HIGH",
  "explanation": "Clear, concise explanation of the difference"
}

EXAMPLES:
- "2024-12-01" vs "12/01/2024": semantically same, format difference, LOW severity
- "John Smith" vs "John Smyth": typo, MEDIUM severity
- "$1,000.00" vs "$2,000.00": content difference, HIGH severity
- Field at (100, 50) vs (102, 53): minor position shift, not significant
"""

LAYOUT_ANALYSIS_PROMPT = """
You are a document layout expert.

OBJECTIVE:
Analyze the overall layout similarity between two documents.

CONTEXT:
You will receive coordinate data for all fields from both documents.

INSTRUCTIONS:
1. Compare field positions and determine if documents have similar layout
2. Identify fields that moved significantly
3. Identify missing or extra fields
4. Calculate overall layout similarity (0.0 to 1.0)

OUTPUT FORMAT:
Return ONLY a JSON object:
{
  "layout_similarity_score": 0.85,
  "similar_structure": true/false,
  "fields_in_similar_positions": 18,
  "fields_in_different_positions": 2,
  "missing_in_reference": ["field1", "field2"],
  "extra_in_reference": ["field3"],
  "position_notes": "Description of major layout differences or confirmation of alignment"
}

SCORING GUIDE:
- 0.95-1.0: Nearly identical layout
- 0.85-0.94: Very similar with minor shifts
- 0.70-0.84: Similar structure with some rearrangement
- 0.50-0.69: Partially similar layout
- 0.0-0.49: Different layouts
"""


def get_extraction_prompt():
    """Get prompt for field extraction with coordinates"""
    return EXTRACT_WITH_COORDINATES_PROMPT


def get_page_summary_prompt():
    """Get prompt for page content summarization"""
    return PAGE_SUMMARY_PROMPT


def get_difference_explanation_prompt(field_name: str, main_value: str, reference_value: str, 
                                      main_coords: dict, ref_coords: dict):
    """
    Get prompt for explaining differences between field values
    
    Args:
        field_name: Name of the field being compared
        main_value: Value from main PDF
        reference_value: Value from reference PDF
        main_coords: Coordinates from main PDF
        ref_coords: Coordinates from reference PDF
    
    Returns:
        Formatted prompt string
    """
    return EXPLAIN_DIFFERENCE_PROMPT.format(
        field_name=field_name,
        main_value=main_value,
        reference_value=reference_value,
        main_coordinates=main_coords,
        reference_coordinates=ref_coords
    )


def get_layout_analysis_prompt():
    """Get prompt for layout similarity analysis"""
    return LAYOUT_ANALYSIS_PROMPT

