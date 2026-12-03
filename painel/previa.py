"""Gera a prévia de site de um lead (HTML + PNG). Nunca envia WhatsApp nem e-mail."""
import html
import os
import re
import time

from estado import DADOS
from previa_png import cartao, fotografar_html


DIR_PREVIAS = os.path.join(DADOS, "previas")


def pasta_previa(lead_id):
    seguro = re.sub(r"[^A-Za-z0-9._-]+", "_", str(lead_id or "lead"))[:120] or "lead"
    caminho = os.path.join(DIR_PREVIAS, seguro)
    # recusa path traversal mesmo se o id vier estranho
    raiz = os.path.realpath(DIR_PREVIAS)
    os.makedirs(DIR_PREVIAS, exist_ok=True)
    real = os.path.realpath(caminho)
    if real != raiz and not real.startswith(raiz + os.sep):
        raise ValueError("identificador de prévia inválido")
    return caminho


def _esc(valor):
    return html.escape(str(valor or ""), quote=True)


def _nota_txt(lead):
    nota = lead.get("nota")
    if not nota:
        return ""
    aval = lead.get("avaliacoes") or 0
    n = str(nota).replace(".", ",")
    return f"★ {n} no Google" + (f" · {aval} avaliações" if aval else "")


def gancho_m1(lead):
    """Texto do gancho (depois da saudação). Não é enviado por este módulo."""
    nome = lead.get("nome") or "vocês"
    nota = lead.get("nota")
    aval = lead.get("avaliacoes") or 0
    falta = "sem site próprio no Google" if not (lead.get("site") or "").strip() or "instagram.com" in (lead.get("site") or "").lower() else "com espaço para aparecer melhor no Google"
    if nota and aval:
        fato = f"Vi a {nome} no Google com nota {str(nota).replace('.', ',')} em {aval} avaliações, mas {falta}."
    elif nota:
        fato = f"Vi a {nome} no Google com nota {str(nota).replace('.', ',')}, mas {falta}."
    else:
        fato = f"Vi a {nome} no Google, mas {falta}."
    return (fato + " Hoje o cliente novo chega mais por indicação ou vocês também pegam pelo Google? "
            "Se não quiser receber, é só avisar.")


def montar_html(lead):
    nome = _esc(lead.get("nome") or "Sua empresa")
    nicho = _esc(lead.get("categoria") or lead.get("nicho") or "Atendimento")
    cidade = _esc(" — ".join(p for p in (lead.get("cidade"), lead.get("uf")) if p) or "sua cidade")
    bairro = _esc(lead.get("bairro") or "")
    nota = _esc(_nota_txt(lead))
    local = " · ".join(p for p in (bairro, cidade) if p)
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{nome} — prévia SITH.IA</title>
<style>
  :root {{ --bg:#f6f3fb; --ink:#1c1430; --muted:#5c5270; --acento:#6d46c7; --card:#fff; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Georgia,"Times New Roman",serif; background:var(--bg); color:var(--ink); }}
  header {{ background:linear-gradient(160deg,#1c1430,#3d2a6e); color:#f6f3fb; padding:48px 24px 56px; }}
  .selo {{ display:inline-block; font:600 11px/1.2 sans-serif; letter-spacing:.08em; text-transform:uppercase;
           border:1px solid rgba(255,255,255,.35); padding:6px 10px; border-radius:999px; margin-bottom:18px; }}
  h1 {{ font-size:34px; margin:0 0 8px; }}
  .sub {{ font:16px/1.5 sans-serif; opacity:.85; }}
  .nota {{ margin-top:14px; font:15px/1.4 sans-serif; color:#f3d27a; }}
  main {{ max-width:640px; margin:-28px auto 48px; padding:0 16px; }}
  .card {{ background:var(--card); border-radius:18px; padding:24px; box-shadow:0 10px 30px rgba(28,20,48,.08); margin-bottom:16px; }}
  h2 {{ font-size:22px; margin:0 0 8px; }}
  p {{ font:16px/1.55 sans-serif; color:var(--muted); margin:0; }}
  .cta {{ display:block; text-align:center; background:var(--acento); color:#fff; text-decoration:none;
         font:600 16px/1 sans-serif; padding:16px; border-radius:12px; }}
  footer {{ text-align:center; font:12px/1.5 sans-serif; color:var(--muted); padding:8px 16px 32px; }}
</style>
</head>
<body>
  <header>
    <div class="selo">Prévia SITH.IA · não enviada</div>
    <h1>{nome}</h1>
    <div class="sub">{nicho} · {local}</div>
    {f'<div class="nota">{nota}</div>' if nota else ''}
  </header>
  <main>
    <div class="card">
      <h2>Atendimento com cara de casa.</h2>
      <p>Uma página clara, que funciona no celular, com o que o cliente precisa ver antes de chamar: quem vocês são, o que fazem e como falar com vocês.</p>
    </div>
    <div class="card">
      <h2>Quem pesquisa, encontra.</h2>
      <p>A prévia mostra como {nome} pode aparecer para quem busca {nicho.lower()} em {cidade}. É um rascunho para conversa — o site final é ajustado com vocês.</p>
    </div>
    <a class="cta" href="#">Falar no WhatsApp</a>
  </main>
  <footer>Prévia gerada pela SITH.IA para uso interno. Este arquivo não é disparado sozinho no WhatsApp.</footer>
</body>
</html>
"""


def gerar(lead, usar_chrome=True):
    """Cria HTML + PNG no disco do CRM. Nunca envia mensagem.

    A chave previa.enviada permanece False. Não importa whatsapp nem disparo.
    """
    if not lead or not lead.get("id"):
        raise ValueError("lead sem id")
    pasta = pasta_previa(lead["id"])
    os.makedirs(pasta, exist_ok=True)
    html_path = os.path.join(pasta, "index.html")
    png_path = os.path.join(pasta, "previa.png")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(montar_html(lead))
    origem_png = "cartao"
    if usar_chrome and fotografar_html(html_path, png_path):
        origem_png = "chrome"
    else:
        cartao(png_path, lead.get("nome") or "Empresa",
               lead.get("categoria") or lead.get("nicho") or "",
               lead.get("nota") or "", lead.get("cidade") or "",
               lead.get("avaliacoes") or 0)
    info = {
        "html": html_path,
        "png": png_path,
        "gerado_em": time.time(),
        "enviada": False,
        "origem_png": origem_png,
        "gancho": gancho_m1(lead),
    }
    lead["previa"] = {"html": os.path.relpath(html_path, DADOS), "png": os.path.relpath(png_path, DADOS),
                      "gerado_em": info["gerado_em"], "enviada": False, "origem_png": origem_png,
                      "gancho": info["gancho"]}
    return info


def recusar_envio(pedido):
    """Qualquer pedido de envio automático desta prévia é recusado."""
    if not isinstance(pedido, dict):
        return None
    for chave in ("enviar", "enviar_whatsapp", "disparar", "mandar"):
        if pedido.get(chave):
            return "A prévia não é enviada automaticamente. O Star-Lord só manda o print depois que o cliente responder e aceitar ver a imagem."
    return None
