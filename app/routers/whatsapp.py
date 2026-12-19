import hashlib
import hmac
import json
import os
import logging
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Request, Query, HTTPException, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from pydantic import BaseModel
from typing import Optional
from app.deps import get_db, get_current_user
from app.models import Cliente, Usuario, Empresa, Servico, MensagemWhatsapp
from app.schemas import (
    ConversaOut,
    MensagemWhatsappOut,
    ConversaMensagensOut,
    EnviarConversaRequest,
)
from app.services.whatsapp_service import (
    normalizar_telefone,
    enviar_mensagem_texto,
    enviar_mensagem_template,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook/whatsapp-meta", tags=["whatsapp"])
router_api = APIRouter(prefix="/whatsapp", tags=["whatsapp"])

WEBHOOK_VERIFY_TOKEN = os.environ["WHATSAPP_WEBHOOK_VERIFY_TOKEN"]
# App Secret do app da Meta: usado para validar a assinatura (X-Hub-Signature-256) dos POSTs.
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET")
FRONTEND_BASE_URL = "https://barbeross.com.br"

TIPOS_NAO_TEXTUAIS = {
    "audio": "um áudio",
    "image": "uma imagem",
    "video": "um vídeo",
    "sticker": "uma figurinha",
    "document": "um documento",
    "location": "uma localização",
    "contacts": "um contato",
    "reaction": "uma reação",
}


class EnviarTextoRequest(BaseModel):
    telefone: str
    texto: str


class EnviarTemplateRequest(BaseModel):
    telefone: str
    nome_template: str
    idioma: str = "pt_BR"
    parametros: Optional[list] = None


def montar_resposta_faq(texto_recebido: str, empresa: Empresa, db: Session) -> str:
    """Gera resposta automática baseada em palavras-chave simples."""
    texto = texto_recebido.lower()

    horario = (
        f"{empresa.horario_abertura} às {empresa.horario_fechamento}"
        if empresa.horario_abertura and empresa.horario_fechamento
        else "Não informado. Entre em contato para saber nossos horários."
    )
    endereco = empresa.endereco or "Não informado."
    link = f"{FRONTEND_BASE_URL}/{empresa.slug}" if empresa.slug else FRONTEND_BASE_URL

    if any(p in texto for p in ["horário", "horario", "que horas", "funciona"]):
        return f"Nosso horário de funcionamento é: {horario}"

    if any(p in texto for p in ["endereço", "endereco", "onde fica", "localização", "localizacao"]):
        return f"Estamos localizados em: {endereco}"

    if any(p in texto for p in ["pagamento", "pagar", "cartão", "cartao", "pix", "dinheiro"]):
        formas = empresa.formas_pagamento or "Não informado. Entre em contato para saber as formas de pagamento aceitas."
        return f"Formas de pagamento aceitas: {formas}"

    if any(p in texto for p in ["serviço", "servico", "corte", "faz o que", "o que vocês fazem", "o que voces fazem"]):
        servicos = (
            db.query(Servico)
            .filter(Servico.empresa_id == empresa.id, Servico.ativo.is_(True))
            .all()
        )
        if servicos:
            lista = "\n".join(f"• {s.nome}" for s in servicos)
            return f"Nossos serviços:\n\n{lista}\n\nPara agendar, acesse: {link}"
        return f"No momento não temos serviços cadastrados. Entre em contato para saber mais."

    if any(p in texto for p in ["cancelar", "cancelamento", "remarcar", "remarcação", "remarcacao", "desmarcar"]):
        return (
            f"Para cancelar ou remarcar seu horário, acesse: {link}\n\n"
            f"Se preferir, nos avise por aqui o quanto antes que ajudamos você."
        )

    if any(p in texto for p in ["sem agendamento", "sem hora marcada", "encaixe", "passar sem marcar", "chegar sem marcar"]):
        return (
            f"Recomendamos agendar previamente para garantir seu horário: {link}\n\n"
            f"Encaixes dependem da disponibilidade do momento — pode não haver vaga imediata sem agendamento."
        )

    return (
        f"Olá! Sobre a {empresa.nome}:\n\n"
        f"📍 Endereço: {endereco}\n"
        f"🕐 Horário: {horario}\n\n"
        f"Para agendar um horário, acesse: {link}"
    )


def montar_mensagem_boas_vindas(empresa: Empresa) -> str:
    """Mensagem para números não cadastrados como clientes."""
    link = f"{FRONTEND_BASE_URL}/{empresa.slug}" if empresa.slug else FRONTEND_BASE_URL
    return (
        f"Olá! Bem-vindo(a) à {empresa.nome} 👋\n\n"
        f"Para agendar seu horário, acesse: {link}\n\n"
        f"Qualquer dúvida, estamos por aqui!"
    )


def montar_resposta_nao_textual(tipo: str, empresa: Empresa) -> str:
    """Resposta para tipos de mensagem que não conseguimos processar (áudio, imagem, etc)."""
    descricao = TIPOS_NAO_TEXTUAIS.get(tipo, "sua mensagem")
    link = f"{FRONTEND_BASE_URL}/{empresa.slug}" if empresa.slug else FRONTEND_BASE_URL
    return (
        f"Recebemos {descricao}, mas por enquanto só conseguimos responder mensagens de texto. 🙏\n\n"
        f"Para agendar um horário, acesse: {link}\n"
        f"Ou nos escreva sua dúvida em texto que te ajudamos!"
    )


def _assinatura_valida(corpo: bytes, cabecalho: Optional[str]) -> bool:
    """Confere o HMAC-SHA256 do corpo bruto contra o header X-Hub-Signature-256 da Meta."""
    if not WHATSAPP_APP_SECRET or not cabecalho or not cabecalho.startswith("sha256="):
        return False
    esperado = hmac.new(WHATSAPP_APP_SECRET.encode(), corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado.encode(), cabecalho[len("sha256="):].encode())


@router.get("")
def verificar_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
):
    """Handshake de verificação que a Meta faz ao configurar o webhook."""
    if hub_mode == "subscribe" and hub_verify_token == WEBHOOK_VERIFY_TOKEN:
        return PlainTextResponse(content=hub_challenge)
    raise HTTPException(status_code=403, detail="Token de verificação inválido")


@router.post("")
async def receber_mensagem(request: Request, db: Session = Depends(get_db)):
    """Recebe eventos de mensagens/status da Cloud API e responde automaticamente."""
    if not WHATSAPP_APP_SECRET:
        logger.error("WHATSAPP_APP_SECRET nao configurado; POST do webhook rejeitado")
        raise HTTPException(status_code=503, detail="Webhook indisponivel")
    corpo = await request.body()
    if not _assinatura_valida(corpo, request.headers.get("X-Hub-Signature-256")):
        logger.warning("Assinatura invalida no webhook do WhatsApp")
        raise HTTPException(status_code=403, detail="Assinatura invalida")
    try:
        body = json.loads(corpo)
    except ValueError:
        raise HTTPException(status_code=400, detail="Corpo invalido")

    try:
        entry = body.get("entry", [])[0]
        change = entry.get("changes", [])[0]
        value = change.get("value", {})
        mensagens = value.get("messages")

        if not mensagens:
            # Pode ser evento de status (entregue/lido/reação sem mensagem), ignora
            return {"status": "ignored"}

        phone_number_id = value.get("metadata", {}).get("phone_number_id")
        empresa = (
            db.query(Empresa).filter(Empresa.whatsapp_phone_number_id == phone_number_id).first()
            if phone_number_id
            else None
        )

        if not empresa:
            logger.warning(f"Nenhuma empresa encontrada para phone_number_id={phone_number_id}")
            return {"status": "ignored"}

        # Define o tenant desta conexão para que o RLS permita as queries seguintes.
        # Seguro porque empresa.id veio de uma busca legítima por phone_number_id acima.
        db.execute(
            text("SELECT set_config('app.current_empresa_id', :empresa_id, false)"),
            {"empresa_id": str(empresa.id)},
        )


        mensagem = mensagens[0]
        numero_origem = normalizar_telefone(mensagem.get("from", ""))
        tipo_mensagem = mensagem.get("type", "unknown")

        if tipo_mensagem != "text":
            logger.info(f"Mensagem não-textual recebida ({tipo_mensagem}) de {numero_origem}, empresa_id={empresa.id}")
            resposta = montar_resposta_nao_textual(tipo_mensagem, empresa)
            try:
                await enviar_mensagem_texto(numero_origem, resposta)
            except Exception as e:
                logger.error(f"Falha ao enviar resposta não-textual para {numero_origem}: {e}")
            return {"status": "received"}

        texto = mensagem.get("text", {}).get("body", "")

        clientes = (
            db.query(Cliente)
            .filter(Cliente.empresa_id == empresa.id, Cliente.telefone.isnot(None))
            .all()
        )
        cliente_encontrado = next(
            (c for c in clientes if normalizar_telefone(c.telefone) == numero_origem),
            None,
        )

        if cliente_encontrado:
            logger.info(f"Mensagem de cliente conhecido (empresa_id={empresa.id}): {texto}")
            resposta = montar_resposta_faq(texto, empresa, db)

            db.add(MensagemWhatsapp(
                empresa_id=empresa.id,
                cliente_id=cliente_encontrado.id,
                direcao="recebida",
                origem="cliente",
                tipo="texto",
                conteudo=texto,
                whatsapp_message_id=mensagem.get("id"),
            ))
            db.commit()
        else:
            logger.info(f"Mensagem de número não cadastrado ({numero_origem}, empresa_id={empresa.id}): {texto}")
            resposta = montar_mensagem_boas_vindas(empresa)

        try:
            await enviar_mensagem_texto(numero_origem, resposta)
            if cliente_encontrado:
                db.add(MensagemWhatsapp(
                    empresa_id=empresa.id,
                    cliente_id=cliente_encontrado.id,
                    direcao="enviada",
                    origem="agente",
                    tipo="texto",
                    conteudo=resposta,
                ))
                db.commit()
        except Exception as e:
            logger.error(f"Falha ao enviar resposta automática para {numero_origem}: {e}")

        return {"status": "received"}

    except (IndexError, KeyError, AttributeError):
        logger.warning(f"Payload de webhook não reconhecido: {body}")
        return {"status": "ignored"}


@router_api.post("/enviar-texto")
async def enviar_texto(
    payload: EnviarTextoRequest,
    usuario: Usuario = Depends(get_current_user),
):
    """Envia mensagem de texto livre. Só funciona dentro da janela de 24h após última mensagem do cliente."""
    try:
        resultado = await enviar_mensagem_texto(payload.telefone, payload.texto)
        return {"status": "enviado", "resultado": resultado}
    except Exception as e:
        logger.error(f"Erro ao enviar mensagem de texto: {e}")
        raise HTTPException(status_code=502, detail="Falha ao enviar mensagem via WhatsApp")


def _truncar_preview(conteudo: Optional[str], limite: int = 60) -> Optional[str]:
    if not conteudo or len(conteudo) <= limite:
        return conteudo
    return conteudo[:limite].rstrip() + "..."


def _buscar_cliente_ou_404(db: Session, cliente_id: int, empresa_id: int) -> Cliente:
    cliente = (
        db.query(Cliente)
        .filter(Cliente.id == cliente_id, Cliente.empresa_id == empresa_id)
        .first()
    )
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")
    return cliente


def _dentro_da_janela_24h(db: Session, empresa_id: int, cliente_id: int) -> bool:
    ultima_recebida = (
        db.query(MensagemWhatsapp)
        .filter(
            MensagemWhatsapp.empresa_id == empresa_id,
            MensagemWhatsapp.cliente_id == cliente_id,
            MensagemWhatsapp.direcao == "recebida",
        )
        .order_by(MensagemWhatsapp.criado_em.desc())
        .first()
    )
    if not ultima_recebida:
        return False
    return (datetime.now(timezone.utc) - ultima_recebida.criado_em) < timedelta(hours=24)


@router_api.get("/conversas", response_model=list[ConversaOut])
def listar_conversas(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Lista clientes com pelo menos uma mensagem, ordenados pela mais recente."""
    subq = (
        db.query(
            MensagemWhatsapp.cliente_id.label("cliente_id"),
            func.max(MensagemWhatsapp.criado_em).label("ultima_em"),
        )
        .filter(MensagemWhatsapp.empresa_id == usuario.empresa_id)
        .group_by(MensagemWhatsapp.cliente_id)
        .subquery()
    )

    resultados = (
        db.query(Cliente, MensagemWhatsapp)
        .join(subq, subq.c.cliente_id == Cliente.id)
        .join(
            MensagemWhatsapp,
            (MensagemWhatsapp.cliente_id == subq.c.cliente_id)
            & (MensagemWhatsapp.criado_em == subq.c.ultima_em),
        )
        .filter(Cliente.empresa_id == usuario.empresa_id)
        .order_by(subq.c.ultima_em.desc())
        .all()
    )

    conversas = []
    vistos = set()
    for cliente, mensagem in resultados:
        if cliente.id in vistos:
            continue
        vistos.add(cliente.id)
        conversas.append(
            ConversaOut(
                id=cliente.id,
                nome=cliente.nome,
                telefone=cliente.telefone,
                preview=_truncar_preview(mensagem.conteudo),
                ultima_mensagem_em=mensagem.criado_em,
                ultima_direcao=mensagem.direcao,
            )
        )
    return conversas


@router_api.get("/conversas/{cliente_id}/mensagens", response_model=ConversaMensagensOut)
def listar_mensagens_conversa(
    cliente_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Retorna a thread de mensagens de um cliente, mais antiga primeiro."""
    _buscar_cliente_ou_404(db, cliente_id, usuario.empresa_id)

    mensagens = (
        db.query(MensagemWhatsapp)
        .filter(
            MensagemWhatsapp.empresa_id == usuario.empresa_id,
            MensagemWhatsapp.cliente_id == cliente_id,
        )
        .order_by(MensagemWhatsapp.criado_em.asc())
        .all()
    )

    return ConversaMensagensOut(
        mensagens=[MensagemWhatsappOut.model_validate(m) for m in mensagens],
        dentro_da_janela_24h=_dentro_da_janela_24h(db, usuario.empresa_id, cliente_id),
    )


@router_api.post("/conversas/{cliente_id}/enviar", response_model=MensagemWhatsappOut)
async def enviar_mensagem_conversa(
    cliente_id: int,
    payload: EnviarConversaRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Envia mensagem de texto livre para um cliente, dentro da janela de 24h."""
    cliente = _buscar_cliente_ou_404(db, cliente_id, usuario.empresa_id)

    if not _dentro_da_janela_24h(db, usuario.empresa_id, cliente_id):
        raise HTTPException(
            status_code=409,
            detail="Fora da janela de 24h. Esta conversa requer um template aprovado para contato proativo.",
        )

    try:
        resultado = await enviar_mensagem_texto(cliente.telefone, payload.texto)
    except Exception as e:
        logger.error(f"Falha ao enviar mensagem manual para cliente_id={cliente_id}: {e}")
        raise HTTPException(status_code=502, detail=f"Falha ao enviar mensagem via WhatsApp: {e}")

    whatsapp_message_id = None
    mensagens_resultado = (resultado or {}).get("messages") or []
    if mensagens_resultado:
        whatsapp_message_id = mensagens_resultado[0].get("id")

    mensagem = MensagemWhatsapp(
        empresa_id=usuario.empresa_id,
        cliente_id=cliente.id,
        direcao="enviada",
        origem="manual",
        tipo="texto",
        conteudo=payload.texto,
        whatsapp_message_id=whatsapp_message_id,
    )
    db.add(mensagem)
    db.commit()
    db.refresh(mensagem)

    return mensagem


@router_api.post("/enviar-template")
async def enviar_template(
    payload: EnviarTemplateRequest,
    usuario: Usuario = Depends(get_current_user),
):
    """Envia mensagem usando template aprovado. Necessário para iniciar conversa fora da janela de 24h."""
    try:
        resultado = await enviar_mensagem_template(
            payload.telefone,
            payload.nome_template,
            payload.idioma,
            payload.parametros,
        )
        return {"status": "enviado", "resultado": resultado}
    except Exception as e:
        logger.error(f"Erro ao enviar mensagem de template: {e}")
        raise HTTPException(status_code=502, detail="Falha ao enviar mensagem via WhatsApp")
