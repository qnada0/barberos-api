import os
from typing import Optional
import httpx

WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
GRAPH_API_VERSION = "v19.0"
GRAPH_API_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{WHATSAPP_PHONE_NUMBER_ID}/messages"


def normalizar_telefone(numero: str) -> str:
    """Remove caracteres não numéricos. Ex: '+55 81 99999-0000' -> '5581999990000'"""
    return "".join(c for c in numero if c.isdigit())


async def enviar_mensagem_texto(telefone_destino: str, texto: str) -> dict:
    """Envia mensagem de texto simples (só funciona dentro da janela de 24h após última mensagem do cliente)."""
    numero = normalizar_telefone(telefone_destino)
    payload = {
        "messaging_product": "whatsapp",
        "to": numero,
        "type": "text",
        "text": {"body": texto},
    }
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(GRAPH_API_URL, json=payload, headers=headers, timeout=15.0)
        response.raise_for_status()
        return response.json()


async def enviar_mensagem_template(
    telefone_destino: str,
    nome_template: str,
    idioma: str = "pt_BR",
    parametros: Optional[list] = None,
) -> dict:
    """Envia mensagem usando template aprovado (necessário para iniciar conversa fora da janela de 24h,
    ex: confirmação de agendamento, lembrete)."""
    numero = normalizar_telefone(telefone_destino)
    components = []
    if parametros:
        components = [
            {
                "type": "body",
                "parameters": [{"type": "text", "text": p} for p in parametros],
            }
        ]
    payload = {
        "messaging_product": "whatsapp",
        "to": numero,
        "type": "template",
        "template": {
            "name": nome_template,
            "language": {"code": idioma},
            "components": components,
        },
    }
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(GRAPH_API_URL, json=payload, headers=headers, timeout=15.0)
        response.raise_for_status()
        return response.json()
