"""
Simple PDF Validation Route
Compares PDFs page-by-page using OpenAI Vision API
"""

import os
import base64
from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse

from ..services.openai_service import OpenAIService
from ..services.pdf_processor import pdf_processor
from ..utils.storage_manager import storage_manager


router = APIRouter(prefix="", tags=["validation"])


def image_to_base64(image_path: str) -> str:
    """Convert image file to base64 string"""
    try:
        with open(image_path, 'rb') as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    except Exception as e:
        print(f"❌ Error encoding image {image_path}: {str(e)}")
        return ""


@router.post("/validate-pdfs", response_model=dict)
async def validate_pdfs(
    main_pdf: UploadFile = File(...),
    validate_pdf: UploadFile = File(...)
):
    """
    Simple PDF validation - compares pages side-by-side using OpenAI Vision.
    
    Args:
        main_pdf: Main/Reference PDF file
        validate_pdf: PDF to validate against main
        
    Returns:
        Page-by-page validation results
    """
    openai_service = OpenAIService()
    
    try:
        print("🚀 Starting PDF validation...")
        
        # Validate file types
        if not main_pdf.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Main file must be a PDF")
        if not validate_pdf.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Validation file must be a PDF")
        
        # Create workspace
        workspace_id, directories = storage_manager.create_comparison_workspace()
        
        # Save uploaded PDFs
        print("📥 Saving PDFs...")
        main_pdf_path = os.path.join(directories["root"], "main.pdf")
        validate_pdf_path = os.path.join(directories["root"], "validate.pdf")
        
        main_content = await main_pdf.read()
        validate_content = await validate_pdf.read()
        
        with open(main_pdf_path, 'wb') as f:
            f.write(main_content)
        with open(validate_pdf_path, 'wb') as f:
            f.write(validate_content)
        
        # Validate PDFs
        print("✅ Validating PDF format...")
        main_valid, main_msg = pdf_processor.validate_pdf(main_pdf_path)
        validate_valid, validate_msg = pdf_processor.validate_pdf(validate_pdf_path)
        
        if not main_valid:
            raise HTTPException(status_code=400, detail=f"Main PDF error: {main_msg}")
        if not validate_valid:
            raise HTTPException(status_code=400, detail=f"Validation PDF error: {validate_msg}")
        
        # Get page counts
        main_page_count = pdf_processor.get_page_count(main_pdf_path)
        validate_page_count = pdf_processor.get_page_count(validate_pdf_path)
        
        print(f"📄 Main PDF: {main_page_count} pages")
        print(f"📄 Validation PDF: {validate_page_count} pages")
        
        # Convert PDFs to images
        print("🖼️ Converting PDFs to images...")
        main_images = pdf_processor.convert_pdf_to_images(main_pdf_path, directories["main_pdf"])
        validate_images = pdf_processor.convert_pdf_to_images(validate_pdf_path, directories["reference_pdf"])
        
        # Compare each page pair
        print("🔍 Comparing pages...")
        page_results = []
        max_pages = max(len(main_images), len(validate_images))
        
        for page_num in range(1, max_pages + 1):
            print(f"  Validating page {page_num}...")
            
            # Check if page exists in both PDFs
            if page_num > len(main_images):
                validate_page_image = validate_images[page_num - 1]
                page_results.append({
                    "page": page_num,
                    "valid": False,
                    "differences": ["Page missing in main PDF"],
                    "reason": f"Page {page_num} exists in validation PDF but not in main PDF",
                    "main_image": None,
                    "validate_image": image_to_base64(validate_page_image)
                })
                continue
            
            if page_num > len(validate_images):
                main_page_image = main_images[page_num - 1]
                page_results.append({
                    "page": page_num,
                    "valid": False,
                    "differences": ["Page missing in validation PDF"],
                    "reason": f"Page {page_num} exists in main PDF but not in validation PDF",
                    "main_image": image_to_base64(main_page_image),
                    "validate_image": None
                })
                continue
            
            # Both pages exist - compare them
            main_page_image = main_images[page_num - 1]
            validate_page_image = validate_images[page_num - 1]
            
            # Convert images to base64 for frontend display
            main_image_b64 = image_to_base64(main_page_image)
            validate_image_b64 = image_to_base64(validate_page_image)
            
            # Use OpenAI to compare
            comparison_result = openai_service.compare_two_pages(
                main_page_image,
                validate_page_image
            )
            
            page_results.append({
                "page": page_num,
                "valid": comparison_result.get("valid", False),
                "differences": comparison_result.get("differences", []),
                "reason": comparison_result.get("reason", "Comparison completed"),
                "main_image": main_image_b64,
                "validate_image": validate_image_b64
            })
        
        # Determine overall validation
        all_valid = all(page["valid"] for page in page_results)
        valid_count = sum(1 for page in page_results if page["valid"])
        
        response = {
            "overall_valid": all_valid,
            "total_pages": len(page_results),
            "valid_pages": valid_count,
            "invalid_pages": len(page_results) - valid_count,
            "page_results": page_results
        }
        
        print(f"✅ Validation complete! Overall: {response['overall_valid']}")
        print(f"   Valid pages: {valid_count}/{len(page_results)}")
        
        # Cleanup workspace
        try:
            storage_manager.cleanup_workspace(directories["root"])
        except Exception as e:
            print(f"⚠️ Cleanup warning: {str(e)}")
        
        return JSONResponse(content=response)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error during validation: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"PDF validation failed: {str(e)}"
        )

