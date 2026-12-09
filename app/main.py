from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import auth, comments, projects, tasks

app = FastAPI(
    title="CollabBoard API",
    description=(
        "A team task and project management REST API with JWT auth, "
        "role-based access control, filtering and pagination."
    ),
    version="1.0.0",
)

Base.metadata.create_all(bind=engine)

# Browser frontends (e.g. the Vercel-hosted CollabBoard web app) call this API
# cross-origin. Bearer-token auth only, so an open CORS policy is safe here.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

API = "/api/v1"
app.include_router(auth.router, prefix=API)
app.include_router(projects.router, prefix=API)
app.include_router(tasks.router, prefix=API)
app.include_router(comments.router, prefix=API)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


@app.get("/", tags=["meta"])
def root():
    return {
        "name": "CollabBoard API",
        "docs": "/docs",
        "health": "/health",
        "api": API,
    }
