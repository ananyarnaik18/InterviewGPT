from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.database import Base, engine
from app.core.rate_limit import limiter
from app.routers import auth, dashboard, evaluation, health, interview, reports, resume

# Ensure all models are imported for metadata creation
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    if settings.APP_ENV != "testing":
        try:
            Base.metadata.create_all(bind=engine)
        except Exception:
            # Allow app boot for /health inspection even if DB is temporarily unreachable
            pass
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        description="Your Resume. Your Skills. Your Interview. Powered by AI.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded. Please wait briefly and try again."},
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
        return JSONResponse(
            status_code=503,
            content={"detail": "Database connection error. Ensure MySQL is running and configured."},
        )

    # Include Capacitor native WebView origins alongside configured web origins
    mobile_origins = [
        "https://localhost",
        "http://localhost",
        "capacitor://localhost",
        "ionic://localhost",
    ]
    allowed_origins = list(dict.fromkeys([*settings.cors_origins_list, *mobile_origins]))

    cors_kwargs = {
        "allow_origins": allowed_origins,
        "allow_credentials": True,
        "allow_methods": ["*"],
        "allow_headers": ["*"],
    }
    if settings.CORS_ORIGIN_REGEX.strip():
        cors_kwargs["allow_origin_regex"] = settings.CORS_ORIGIN_REGEX.strip()
    elif settings.APP_ENV != "production":
        cors_kwargs["allow_origin_regex"] = (
            r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$"
        )

    app.add_middleware(CORSMiddleware, **cors_kwargs)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(resume.router)
    app.include_router(interview.router)
    app.include_router(evaluation.router)
    app.include_router(reports.router)
    app.include_router(dashboard.router)

    return app


app = create_app()
