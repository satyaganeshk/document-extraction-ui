"""
Application Configuration
Manages environment variables and application settings.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables"""
    
    # API Settings
    APP_NAME: str = "Document Extraction API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # OpenAI Settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    # CORS Settings
    ALLOWED_ORIGINS: list = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"  # In production, replace with specific frontend URLs
    ]
    
    # Server Settings
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    # File Upload Settings
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_EXTENSIONS: set = {".jpg", ".jpeg", ".png", ".pdf", ".tiff", ".bmp"}
    
    # PDF Comparison Settings
    PDF_UPLOAD_FOLDER: str = os.getenv("PDF_UPLOAD_FOLDER", "uploads")
    MAX_PDF_SIZE: int = 50 * 1024 * 1024  # 50 MB for PDFs
    IMAGE_DPI: int = int(os.getenv("IMAGE_DPI", "300"))  # Resolution for PDF to image conversion
    COMPARISON_THRESHOLD: float = float(os.getenv("COMPARISON_THRESHOLD", "0.95"))  # 95% for PASS
    PAGE_SIMILARITY_THRESHOLD: float = float(os.getenv("PAGE_SIMILARITY_THRESHOLD", "0.7"))  # 70% for page matching
    COORDINATE_TOLERANCE: int = int(os.getenv("COORDINATE_TOLERANCE", "10"))  # 10 pixels for alignment
    
    def validate(self):
        """Validate required settings"""
        if not self.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY environment variable is required")


# Create settings instance
settings = Settings()

