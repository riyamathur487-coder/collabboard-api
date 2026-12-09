from fastapi import FastAPI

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
