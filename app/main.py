
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router
from app.core.config import get_settings, BASE_DIR
from app.core.logging import configure_logging
from app.services.audit import init_db


configure_logging()

settings = get_settings()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
)


# Register API endpoints
app.include_router(router)


# Serve frontend CSS and JavaScript
app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)


# Configure templates
templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)


# Verify DynamoDB when the application starts
@app.on_event("startup")
def startup_event():
    init_db()


# Homepage
@app.get("/", response_class=HTMLResponse)
def home(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "request": request,
            "app_name": settings.app_name,
        },
    )
