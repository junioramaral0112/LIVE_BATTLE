"""
Live Battle — Aplicação FastAPI.

Engine de interação para lives: EVENTOS → REGRAS → AÇÕES → JOGO.
Primeiro jogo: GIFT = VOTO.
"""
import logging
from contextlib import asynccontextmanager
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .api import auth, battles, gift_rules, lives, profile, public, templates
from .config import get_settings
from .database import Base, SessionLocal, engine
from .integrations.manager import provider_manager
from .seed import seed
from .services.live_service import manager as live_state_manager
from .websocket.overlay import overlay_endpoint

settings = get_settings()


def setup_logging() -> None:
    log_dir = Path(settings.LOG_DIR_PATH)
    log_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    if root.handlers:  # já configurado (ex.: testes)
        return
    root.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    )
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = RotatingFileHandler(
        log_dir / "livebattle.log", maxBytes=5_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger = logging.getLogger("livebattle")
    logger.info("=" * 60)
    logger.info("LIVE BATTLE iniciando (env=%s)", settings.ENV)

    # Banco: cria tabelas + seed demo (idempotente)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed(db)
        # Reconstrói o estado quente das lives ativas a partir do banco
        live_state_manager.rebuild_all(db)
    finally:
        db.close()

    logger.info("APP_READY — dashboard em http://localhost:%s (overlay em /overlay/{public_id})", settings.PORT)
    yield

    await provider_manager.stop_all()
    logger.info("LIVE BATTLE encerrado")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Engine de interação para lives — eventos viram jogo. Primeiro mecanismo: GIFT = VOTO.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API REST ──
app.include_router(auth.router)
app.include_router(battles.router)
app.include_router(gift_rules.router)
app.include_router(lives.router)
app.include_router(profile.router)
app.include_router(templates.router)
app.include_router(public.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/health")
def health_simple() -> dict:
    """Health check público (ETAPA 7 do deploy)."""
    return {"status": "ok"}


# ── WebSocket do overlay (somente leitura) ──
@app.websocket("/ws/overlay/{public_id}")
async def ws_overlay(websocket: WebSocket, public_id: str):
    await overlay_endpoint(websocket, public_id)


# ── Página do overlay ──
@app.get("/overlay/{public_id}", response_class=HTMLResponse)
def overlay_page(public_id: str):
    template_path = Path(__file__).parent / "templates" / "overlay.html"
    html = template_path.read_text(encoding="utf-8")
    html = html.replace("__PUBLIC_ID__", public_id)
    return HTMLResponse(html)


# ── Arquivos estáticos ──
# /assets  → imagens dos templates e da aplicação (NÃO o build do frontend)
assets_dir = Path(settings.ASSETS_DIR)
if assets_dir.is_dir():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

uploads_dir = Path(settings.STORAGE_DIR) / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

# ── Dashboard (SPA buildada) ──
_dist = Path(settings.FRONTEND_DIST)

# /static → JS/CSS do dashboard buildado (Vite assetsDir = "static").
# Sem este mount, o index.html referenciaria /assets/index-*.js — que colidiria
# com o mount de IMAGENS acima → 404 nos assets → página branca.
if (_dist / "static").is_dir():
    app.mount("/static", StaticFiles(directory=str(_dist / "static")), name="static")

if _dist.is_dir() and (_dist / "index.html").exists():

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = (_dist / full_path).resolve()
        if full_path and candidate.is_file() and _dist.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(_dist / "index.html")


def run() -> None:
    """Execução direta: python -m app.main"""
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    run()
