"""
PDF Processing Service using PyMuPDF (fitz)
Handles PDF to image conversion and metadata extraction
"""
import fitz  # PyMuPDF
import os
from PIL import Image
import json
from typing import List, Dict, Tuple


class PDFProcessor:
    def __init__(self, dpi: int = 300):
        """
        Initialize PDF processor
        
        Args:
            dpi: Resolution for PDF to image conversion (default 300)
        """
        self.dpi = dpi
        self.zoom = dpi / 72  # PDF default is 72 DPI
        
    def convert_pdf_to_images(self, pdf_path: str, output_dir: str) -> List[str]:
        """
        Convert all pages of a PDF to PNG images
        
        Args:
            pdf_path: Path to the PDF file
            output_dir: Directory to save images
            
        Returns:
            List of image file paths
        """
        try:
            # Create output directory if it doesn't exist
            os.makedirs(output_dir, exist_ok=True)
            
            # Open PDF
            pdf_document = fitz.open(pdf_path)
            image_paths = []
            
            # Convert each page
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                
                # Create transformation matrix for high resolution
                mat = fitz.Matrix(self.zoom, self.zoom)
                
                # Render page to pixmap
                pix = page.get_pixmap(matrix=mat, alpha=False)
                
                # Generate output path
                image_path = os.path.join(output_dir, f"page_{page_num + 1}.png")
                
                # Save as PNG
                pix.save(image_path)
                image_paths.append(image_path)
                
                print(f"✅ Converted page {page_num + 1}/{len(pdf_document)}")
            
            pdf_document.close()
            print(f"📄 Successfully converted {len(image_paths)} pages from PDF")
            
            return image_paths
            
        except Exception as e:
            raise Exception(f"Error converting PDF to images: {str(e)}")
    
    def extract_page_metadata(self, pdf_path: str) -> Dict:
        """
        Extract metadata from PDF for page matching
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dictionary with page count, dimensions, and text previews
        """
        try:
            pdf_document = fitz.open(pdf_path)
            
            metadata = {
                "page_count": len(pdf_document),
                "pages": []
            }
            
            # Extract info for each page
            for page_num in range(len(pdf_document)):
                page = pdf_document[page_num]
                
                # Get page dimensions
                rect = page.rect
                
                # Extract text (first 500 characters for preview)
                text = page.get_text()[:500]
                
                page_info = {
                    "page_number": page_num + 1,
                    "width": rect.width,
                    "height": rect.height,
                    "rotation": page.rotation,
                    "text_preview": text.strip(),
                    "text_length": len(page.get_text())
                }
                
                metadata["pages"].append(page_info)
            
            pdf_document.close()
            
            return metadata
            
        except Exception as e:
            raise Exception(f"Error extracting PDF metadata: {str(e)}")
    
    def get_page_text(self, pdf_path: str, page_num: int) -> str:
        """
        Extract full text from a specific page
        
        Args:
            pdf_path: Path to the PDF file
            page_num: Page number (1-indexed)
            
        Returns:
            Full text content of the page
        """
        try:
            pdf_document = fitz.open(pdf_path)
            
            if page_num < 1 or page_num > len(pdf_document):
                raise ValueError(f"Page number {page_num} out of range (1-{len(pdf_document)})")
            
            page = pdf_document[page_num - 1]  # Convert to 0-indexed
            text = page.get_text()
            
            pdf_document.close()
            
            return text
            
        except Exception as e:
            raise Exception(f"Error extracting text from page {page_num}: {str(e)}")
    
    def validate_pdf(self, pdf_path: str) -> Tuple[bool, str]:
        """
        Validate if file is a readable PDF
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check file exists
            if not os.path.exists(pdf_path):
                return False, "File does not exist"
            
            # Check file extension
            if not pdf_path.lower().endswith('.pdf'):
                return False, "File is not a PDF"
            
            # Try to open with PyMuPDF
            pdf_document = fitz.open(pdf_path)
            
            # Check if encrypted/password protected
            if pdf_document.is_encrypted:
                pdf_document.close()
                return False, "PDF is password protected"
            
            # Check if has pages
            if len(pdf_document) == 0:
                pdf_document.close()
                return False, "PDF has no pages"
            
            pdf_document.close()
            return True, "PDF is valid"
            
        except Exception as e:
            return False, f"Error validating PDF: {str(e)}"
    
    def get_page_count(self, pdf_path: str) -> int:
        """
        Get number of pages in PDF
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Number of pages
        """
        try:
            pdf_document = fitz.open(pdf_path)
            count = len(pdf_document)
            pdf_document.close()
            return count
        except Exception as e:
            raise Exception(f"Error getting page count: {str(e)}")


# Singleton instance
pdf_processor = PDFProcessor()

