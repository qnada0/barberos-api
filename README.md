# BarberOS API

Backend of **BarberOS**, a multi-tenant SaaS for barbershop management (scheduling, clients, services, staff, dashboard and WhatsApp integration). Built and operated solo by Rafael Andrade ([Andrade Automações](https://github.com/qnada0)), Recife, Brazil. The API runs in production, and the web app is live at [barbeross.com.br](https://www.barbeross.com.br/).

> **Resumo (PT-BR):** API do BarberOS, SaaS multi-tenant para gestão de barbearias. FastAPI + PostgreSQL com Row Level Security para isolar cada barbearia (tenant), migrations com Alembic, deploy com Docker em AWS EC2 e integração com a WhatsApp Cloud API (webhook e envio de mensagens). Código publicado como portfólio.

## Stack

- Python 3.9, FastAPI, Uvicorn
- PostgreSQL with Row Level Security (multi-tenant)
- SQLAlchemy models and Alembic migrations
- Rate limiting (slowapi), HTTP client (httpx)
- Docker / Docker Compose, deployed on AWS EC2

## Architecture highlights

- **Tenant isolation in the database, not only in the app.** Each request sets the current tenant on the DB session; RLS policies filter every relevant table through a helper function (`barber.current_empresa_id_safe()`) that returns `NULL` instead of failing when no tenant is set. The session setting is reset when the session closes, so a pooled connection never leaks a tenant into the next request.
- **Authenticated vs. public routes.** Authenticated routes require a valid tenant. Public routes (online booking page, WhatsApp webhook) have explicit, case-by-case policies.
- **Least-privilege DB role.** The API connects with a restricted role; a separate role is used for migrations.
- **WhatsApp Cloud API.** A webhook endpoint verifies the Meta request signature (`X-Hub-Signature-256`, HMAC-SHA256), receives messages and resolves the tenant by `phone_number_id`; a service module sends replies.
- **Secrets only from the environment.** The app fails at startup if a required variable is missing; there are no default secrets in code.

## Routers

`auth`, `agendamentos` (appointments), `clientes` (clients), `servicos` (services), `funcionarios` (staff), `perfil` (shop profile), `dashboard`, `publico` (public booking) and `whatsapp`. Interactive docs are served at `/docs`.

## Running locally

```bash
cp .env.example .env                 # fill in the values
cp alembic.ini.example alembic.ini   # fill in the database URL
alembic upgrade head                 # needs a reachable PostgreSQL database
docker compose up -d --build
```

The API listens on port 8000 (`http://localhost:8000/docs`). The compose file uses host networking and reads `.env`.

## Status and limitations

- In production, serving real traffic from a single-VM deployment.
- No automated test suite in this repository yet.
- The frontend (React + TypeScript) lives in a separate private repository.

## Rights

© 2026 Andrade Automações. Source available for evaluation only; all rights reserved. No license is granted to use, copy, modify or distribute this code.
