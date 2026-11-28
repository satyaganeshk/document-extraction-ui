"""
Main FastAPI Application
Entry point for the Document Extraction API.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .routes import extraction_router, validation_router
from .schemas.extraction import HealthCheckResponse


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API for extracting structured data from documents using OpenAI's GPT-4o",
    docs_url="/docs",
    redoc_url="/redoc"
)


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include routers
app.include_router(extraction_router)
app.include_router(validation_router)


# Health check endpoint
@app.get("/", response_model=HealthCheckResponse)
async def root():
    """Health check endpoint"""
    return HealthCheckResponse(
        message="Document Extraction API is running",
        version=settings.APP_VERSION,
        status="healthy"
    )


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Detailed health check endpoint"""
    return HealthCheckResponse(
        message="Service is healthy",
        version=settings.APP_VERSION,
        status="healthy"
    )


# Startup event
@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    print(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"📝 Docs available at: http://{settings.HOST}:{settings.PORT}/docs")
    
    # Validate settings
    try:
        settings.validate()
        print("✅ Configuration validated successfully")
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        raise


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    print(f"🛑 Shutting down {settings.APP_NAME}")

