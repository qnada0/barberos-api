import logging
logging.basicConfig(level=logging.INFO)
from fastapi import FastAPI, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi.middleware.cors import CORSMiddleware
from app.routers.auth import router as auth_router
from app.routers.clientes import router as clientes_router
from app.routers.agendamentos import router as agendamentos_router
from app.routers.funcionarios import router as funcionarios_router
from app.routers.servicos import router as servicos_router
from app.routers.dashboard import router as dashboard_router
from app.routers.publico import router as publico_router
from app.routers.perfil import router as perfil_router
from app.routers.whatsapp import router as whatsapp_router, router_api as whatsapp_api_router
from app.database import engine
from app.models import Base

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Barber SaaS API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "https://barber-frontend-dusky.vercel.app",
        "https://barbeross.com.br",
        "https://www.barbeross.com.br",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(clientes_router)
app.include_router(agendamentos_router)
app.include_router(funcionarios_router)
app.include_router(servicos_router)
app.include_router(dashboard_router)
app.include_router(publico_router)
app.include_router(perfil_router)
app.include_router(whatsapp_router)
app.include_router(whatsapp_api_router)

@app.get("/health")
def health():
    return {"ok": True}
