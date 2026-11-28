"""
Extraction Routes
API endpoints for document extraction functionality.
"""

import os
import json
import tempfile
from fastapi import APIRouter, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from typing import Optional

from ..services.openai_service import OpenAIService
from ..schemas.extraction import ExtractionResponse


router = APIRouter(prefix="", tags=["extraction"])


# Default template for extraction
DEFAULT_TEMPLATE = {
    "contract_id": "",
    "seller_names": "",
    "purchase_price": "",
    "isSignaturePresent": False,
    "classification": "",
    "confidence_score": 0,
    "visual_reasoning": ""
}


@router.post("/extract", response_model=dict)
async def extract_document(
    file: UploadFile = File(...),
    template: Optional[str] = Form(None)
):
    """
    Extract data from uploaded document using the provided template.
    
    Args:
        file: The document image file to process
        template: JSON string representing the template structure (optional)
        
    Returns:
        Extracted data as JSON
    """
    openai_service = OpenAIService()
    
    try:
        # Parse template if provided, otherwise use default
        if template:
            try:
                input_template = json.loads(template)
            except json.JSONDecodeError as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid JSON template: {str(e)}"
                )
        else:
            input_template = DEFAULT_TEMPLATE
        
        # Validate file extension
        file_ext = os.path.splitext(file.filename)[1].lower()
        allowed_extensions = {".jpg", ".jpeg", ".png", ".pdf", ".tiff", ".bmp"}
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Extract data using OpenAI service
            result = openai_service.extract_data(tmp_path, input_template)
            return JSONResponse(content=result)
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )


@router.post("/extract-with-template", response_model=dict)
async def extract_with_template(
    file: UploadFile = File(...),
    template: UploadFile = File(...)
):
    """
    Extract data from uploaded document using a template file.
    
    Args:
        file: The document image file to process
        template: JSON file containing the template structure
        
    Returns:
        Extracted data as JSON
    """
    openai_service = OpenAIService()
    
    try:
        # Read and parse template file
        template_content = await template.read()
        try:
            input_template = json.loads(template_content.decode('utf-8'))
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid JSON template file: {str(e)}"
            )
        
        # Validate file extension
        file_ext = os.path.splitext(file.filename)[1].lower()
        allowed_extensions = {".jpg", ".jpeg", ".png", ".pdf", ".tiff", ".bmp"}
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # Extract data using OpenAI service
            result = openai_service.extract_data(tmp_path, input_template)
            return JSONResponse(content=result)
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Extraction failed: {str(e)}"
        )


@router.post("/extract-signatures", response_model=dict)
async def extract_signatures(
    file: UploadFile = File(...),
    template: Optional[str] = Form(None)
):
    """
    Extract signature-line specific fields using a flat template.
    Accepts an optional JSON template string; otherwise uses DEFAULT_TEMPLATE.
    """
    openai_service = OpenAIService()

    try:
        # Parse template if provided
        if template:
            try:
                input_template = json.loads(template)
            except json.JSONDecodeError as e:
                raise HTTPException(status_code=400, detail=f"Invalid JSON template: {str(e)}")
        else:
            input_template = DEFAULT_TEMPLATE

        # Validate file extension
        file_ext = os.path.splitext(file.filename)[1].lower()
        allowed_extensions = {".jpg", ".jpeg", ".png", ".pdf", ".tiff", ".bmp"}
        if file_ext not in allowed_extensions:
            raise HTTPException(status_code=400, detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}")

        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name

        try:
            result = openai_service.extract_signature_data(tmp_path, input_template)
            return JSONResponse(content=result)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Signature extraction failed: {str(e)}")


@router.post("/compare-pdfs", response_model=dict)
async def compare_pdfs(
    main_pdf: UploadFile = File(...),
    reference_pdf: UploadFile = File(...)
):
    """
    Compare two PDF files with intelligent page matching and field alignment analysis.
    
    Args:
        main_pdf: Main PDF file (primary source of truth)
        reference_pdf: Reference PDF file (comparison document)
        
    Returns:
        Comprehensive comparison results with differences, page mappings, and alignment data
    """
    from ..services.pdf_processor import pdf_processor
    from ..services.page_matcher import page_matcher
    from ..services.alignment_analyzer import alignment_analyzer
    from ..services.comparison_service import comparison_service
    from ..utils.storage_manager import storage_manager
    
    openai_service = OpenAIService()
    workspace_id = None
    
    try:
        print("🚀 Starting PDF comparison...")
        
        # Validate file types
        for pdf_file, name in [(main_pdf, "Main PDF"), (reference_pdf, "Reference PDF")]:
            if not pdf_file.filename.lower().endswith('.pdf'):
                raise HTTPException(
                    status_code=400,
                    detail=f"{name} must be a PDF file"
                )
        
        # Create workspace
        workspace_id, directories = storage_manager.create_comparison_workspace()
        
        # Save uploaded PDFs
        print("📥 Saving uploaded PDFs...")
        main_pdf_path = os.path.join(directories["root"], "main.pdf")
        ref_pdf_path = os.path.join(directories["root"], "reference.pdf")
        
        main_content = await main_pdf.read()
        ref_content = await reference_pdf.read()
        
        with open(main_pdf_path, 'wb') as f:
            f.write(main_content)
        with open(ref_pdf_path, 'wb') as f:
            f.write(ref_content)
        
        # Validate PDFs
        print("✅ Validating PDFs...")
        main_valid, main_msg = pdf_processor.validate_pdf(main_pdf_path)
        ref_valid, ref_msg = pdf_processor.validate_pdf(ref_pdf_path)
        
        if not main_valid:
            raise HTTPException(status_code=400, detail=f"Main PDF validation failed: {main_msg}")
        if not ref_valid:
            raise HTTPException(status_code=400, detail=f"Reference PDF validation failed: {ref_msg}")
        
        # Extract metadata for page matching
        print("📊 Extracting PDF metadata...")
        main_metadata = pdf_processor.extract_page_metadata(main_pdf_path)
        ref_metadata = pdf_processor.extract_page_metadata(ref_pdf_path)
        
        # Convert PDFs to images
        print("🖼️ Converting PDFs to images...")
        main_images = pdf_processor.convert_pdf_to_images(main_pdf_path, directories["main_pdf"])
        ref_images = pdf_processor.convert_pdf_to_images(ref_pdf_path, directories["reference_pdf"])
        
        # Smart page matching
        print("🔗 Matching pages intelligently...")
        page_match_result = page_matcher.match_pages_optimally(
            main_metadata["pages"],
            ref_metadata["pages"]
        )
        
        # Extract data with coordinates from all pages
        print("🔍 Extracting data with coordinates...")
        main_data = {}
        ref_data = {}
        
        for page_num, image_path in enumerate(main_images, 1):
            print(f"  Processing main page {page_num}...")
            extracted = openai_service.extract_all_fields_with_coordinates(image_path)
            main_data[f"page_{page_num}"] = extracted
        
        for page_num, image_path in enumerate(ref_images, 1):
            print(f"  Processing reference page {page_num}...")
            extracted = openai_service.extract_all_fields_with_coordinates(image_path)
            ref_data[f"page_{page_num}"] = extracted
        
        # Compare extracted data
        print("⚖️ Comparing data...")
        comparison_result = comparison_service.compare_extracted_data(
            main_data, ref_data, page_match_result
        )
        
        # Extract field coordinates for alignment analysis
        print("📐 Analyzing field alignment...")
        all_main_fields = {}
        all_ref_fields = {}
        
        for page_key, page_data in main_data.items():
            fields = alignment_analyzer.extract_field_coordinates(page_data)
            all_main_fields.update({f"{page_key}_{k}": v for k, v in fields.items()})
        
        for page_key, page_data in ref_data.items():
            fields = alignment_analyzer.extract_field_coordinates(page_data)
            all_ref_fields.update({f"{page_key}_{k}": v for k, v in fields.items()})
        
        # Generate alignment report
        alignment_report = alignment_analyzer.generate_alignment_report(
            all_main_fields, all_ref_fields
        )
        
        # Build final response
        print("✨ Building final response...")
        response = {
            "status": comparison_result["status"],
            "overall_match_percentage": comparison_result["overall_match_percentage"],
            "content_match_score": comparison_result["content_match_score"],
            "pages_processed": {
                "main_pdf": len(main_images),
                "reference_pdf": len(ref_images)
            },
            "page_mappings": page_match_result["mappings"],
            "unmatched_pages": {
                "main_pdf": page_match_result["unmatched_main"],
                "reference_pdf": page_match_result["unmatched_reference"]
            },
            "differences": comparison_result["differences"],
            "alignment_analysis": alignment_report,
            "statistics": {
                "total_fields_compared": comparison_result["total_fields_compared"],
                "matching_fields": comparison_result["matching_fields"],
                "differing_fields": comparison_result["differing_fields"]
            }
        }
        
        # Save results metadata
        storage_manager.save_metadata(directories["root"], response, "comparison_results.json")
        
        print(f"✅ Comparison complete! Status: {response['status']}")
        
        # Clean up workspace after a delay (optional - keep for debugging)
        # storage_manager.cleanup_workspace(directories["root"])
        
        return JSONResponse(content=response)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error during PDF comparison: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"PDF comparison failed: {str(e)}"
        )
    finally:
        # Clean up old workspaces (keep recent ones for debugging)
        try:
            storage_manager.cleanup_old_workspaces(max_age_hours=24)
        except Exception as e:
            print(f"⚠️ Warning: Cleanup failed: {str(e)}")
