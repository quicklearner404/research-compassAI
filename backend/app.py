from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.ask import router as ask_router
from backend.api.library import export_router
from backend.api.library import router as library_router
from backend.api.projects import router as project_router
from backend.api.search import router as search_router
from backend.api.sessions import router as session_router
from backend.core.security import BodySizeLimitMiddleware, SecurityHeadersMiddleware
from backend.database import run_migrations
from backend.research.service import close_paper_search
from config import (
    APP_ENV,
    APP_NAME,
    CORS_ORIGINS,
    ENABLE_API_DOCS,
    MAX_REQUEST_BYTES,
    VERSION,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    run_migrations()
    yield
    await close_paper_search()


app = FastAPI(
    title=f"{APP_NAME} API",
    version=VERSION,
    lifespan=lifespan,
    docs_url="/docs" if ENABLE_API_DOCS else None,
    redoc_url=None,
    openapi_url="/openapi.json" if ENABLE_API_DOCS else None,
)

# Middleware runs outermost-last: CORS sees every response, including the
# early 413 from the body size limit.
app.add_middleware(BodySizeLimitMiddleware, max_bytes=MAX_REQUEST_BYTES)
app.add_middleware(SecurityHeadersMiddleware, hsts=APP_ENV == "production")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,  # auth is a bearer token, never a cookie
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)

app.include_router(session_router)
app.include_router(search_router)
app.include_router(project_router)
app.include_router(library_router)
app.include_router(export_router)
app.include_router(ask_router)


@app.get("/")
def root():
    return {"message": f"{APP_NAME} Backend Running"}
