"""Material de venda de vídeo e reels. Não altera leads, conversas nem automações."""
import json

from estado import config, lock, salvar_config

PADRAO = {
    "pitch": (
        "Vídeo e reels — usar na chamada, com a tela aberta.\n\n"
        "O que a SITH.IA entrega: reels, vídeo publicitário e motions com IA, "
        "para o comércio local postar e mandar no WhatsApp sem equipe interna.\n\n"
        "Como apresentar: mostre um exemplo pronto antes de explicar. "
        "O valor é o cliente novo que o vídeo traz, não a ferramenta.\n\n"
        "Faixa, só se perguntarem, sempre \"a partir de\":\n"
        "Reel IA a partir de R$ 400.\n"
        "Vídeo publicitário IA a partir de R$ 1.000.\n"
        "Lote de 15 vídeos curtos a partir de R$ 4.500.\n\n"
        "Fechar: escopo, prazo e forma de pagamento. Próximo passo com entrada.\n"
        "\"Já tenho equipe\": anote na ficha do lead e não insista.\n"
        "\"Está caro\": compare com um cliente novo. Não invente desconto."
    ),
    "notas": "",
    "links": [
        {"nome": "Exemplo de reel", "url": ""},
        {"nome": "Exemplo de vídeo publicitário", "url": ""},
        {"nome": "Tabela de faixas (vídeo e reels)", "url": ""},
    ],
}


def normalizar(bruto):
    """Completa o que faltar sem gravar. Texto já salvo permanece, inclusive vazio."""
    bruto = bruto if isinstance(bruto, dict) else {}
    pitch = str(bruto["pitch"] if "pitch" in bruto else PADRAO["pitch"])[:4000]
    notas = str(bruto["notas"] if "notas" in bruto else PADRAO["notas"])[:2000]
    origem = bruto["links"] if isinstance(bruto.get("links"), list) else PADRAO["links"]
    links = []
    for item in origem[:12]:
        if not isinstance(item, dict):
            continue
        nome = str(item.get("nome") or "").strip()[:80]
        url = str(item.get("url") or "").strip()[:500]
        if nome or url:
            links.append({"nome": nome or "Material", "url": url})
    return {"pitch": pitch, "notas": notas, "links": links}


def atender(h, metodo, path):
    if path != "/api/material-video":
        return False
    if metodo == "GET":
        h._envia(200, normalizar(config.get("material_video")))
        return True
    if metodo != "POST":
        h._envia(405, {"erro": "Método não permitido."})
        return True
    try:
        dados = h._corpo()
    except (json.JSONDecodeError, UnicodeError, TypeError, ValueError):
        h._envia(400, {"erro": "JSON inválido."})
        return True
    if not isinstance(dados, dict):
        h._envia(400, {"erro": "Envie o material em JSON."})
        return True
    with lock:
        config["material_video"] = normalizar(dados)
    salvar_config()
    h._envia(200, config["material_video"])
    return True
