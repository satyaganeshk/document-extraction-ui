"""
Pydantic Schemas for Extraction Endpoints
"""

from pydantic import BaseModel
from typing import Dict, Any


class HealthCheckResponse(BaseModel):
    """Response model for health check endpoint"""
    message: str
    version: str
    status: str = "healthy"


class ExtractionResponse(BaseModel):
    """Response model for extraction endpoints"""
    data: Dict[str, Any]
    
    class Config:
        json_schema_extra = {
            "example": {
                "data": {
                    "contract_id": "ABC123",
                    "seller_names": "John Doe",
                    "purchase_price": "$500,000",
                    "isSignaturePresent": True
                }
            }
        }

