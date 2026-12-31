import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config
from .cache import cache_get, cache_set, close_redis, redis_client
from .database import engine
from .routers import auth, movie, user, vote

if os.getenv("OMDB_DEMO") == "1":
    try:
        from .services.omdb_demo import close_http_client
    except ImportError:
        from .services.omdb import close_http_client
else:
    from .services.omdb import close_http_client


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await close_http_client()
    await close_redis()
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in config.settings.cors_origins.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def static_cache_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/static/"):
        response.headers.setdefault("Cache-Control", "public, max-age=86400")
    return response


# --- Frontend wiring ---
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Routers
app.include_router(movie.router)
app.include_router(user.router)
app.include_router(auth.router)
app.include_router(vote.router)


async def _render_cached_template(
    request: Request, template_name: str, cache_key: str, ttl: int
) -> HTMLResponse:
    cached_html = await cache_get(cache_key)
    if cached_html is not None:
        return HTMLResponse(content=cached_html)

    response = templates.TemplateResponse(request, template_name)
    html = response.body.decode("utf-8")
    await cache_set(cache_key, html, ttl)
    return response


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return await _render_cached_template(request, "index.html", "view:home", 1800)


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return await _render_cached_template(
        request, "dashboard.html", "view:dashboard", 30
    )


@app.get("/api")
def root():
    return {
        "Message": "Hello, I'm Raghav",
        "Instructions": "Explore my API at www.raghav-art.me/docs",
    }


@app.post("/flush")
async def flush():
    try:
        await redis_client.flushall()
    except Exception:
        pass
    return
