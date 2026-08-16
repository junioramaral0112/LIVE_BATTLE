"""
Live Battle — Configuração central.

Toda configuração vem de variáveis de ambiente / `.env`.
Nunca colocar secrets no código-fonte.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # ── Geral ──
    APP_NAME: str = "Live Battle"
    ENV: str = "development"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"

    # ── Segurança ──
    SECRET_KEY: str = "dev-secret-troque-em-producao"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 dias

    # ── Banco ──
    DATABASE_URL: str = "sqlite:///../storage/livebattle.db"

    # ── Integração TikTok ──
    TIKTOK_USER: str = ""

    # ── Overlay WebSocket ──
    # Origem(es) permitidas no WS do overlay (separadas por vírgula).
    # Vazio = aceita sem Origin (file://) e localhost (modo desenvolvimento).
    ALLOWED_ORIGINS: str = ""

    # ── CORS (dashboard em dev) ──
    CORS_ORIGINS: str = "http://localhost:5173"

    # ── Caminhos ──
    STORAGE_DIR: str = str(PROJECT_ROOT / "storage")
    ASSETS_DIR: str = str(PROJECT_ROOT / "assets")
    TEMPLATES_DIR: str = str(PROJECT_ROOT / "templates")
    FRONTEND_DIST: str = str(PROJECT_ROOT / "frontend" / "dist")
    LOG_DIR_PATH: str = str(PROJECT_ROOT / "logs")

    # ── Usuário demo (seed) ──
    DEMO_EMAIL: str = "demo@livebattle.app"
    DEMO_PASSWORD: str = "demo1234"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


# ── Planos comerciais (arquitetura preparada para cobrança futura) ──
# NÃO criar plano Free nem Agency, conforme decisão de produto.
PLANS: dict[str, dict] = {
    "creator": {
        "name": "Creator",
        "price_monthly": "R$ 19,90",
        "features": [
            "Battles ilimitadas",
            "Templates básicos",
            "Overlay profissional",
            "Ranking ao vivo",
            "Gift Rules",
            "Histórico das lives",
            "Personalização básica",
        ],
    },
    "pro": {
        "name": "Pro",
        "price_monthly": "R$ 49,90",
        "features": [
            "Tudo do Creator",
            "Mais templates",
            "Personalização avançada",
            "Múltiplas battles simultâneas",
            "Analytics por live",
            "Efeitos avançados",
            "Recursos premium",
        ],
    },
}
