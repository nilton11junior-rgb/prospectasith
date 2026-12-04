"""Filtro de lote para prospecção (nota, avaliações, WhatsApp, site, cidade, nicho).

Idade do CNPJ e flag de MEI só cortam o lead quando esses campos já estão preenchidos
no cadastro. Sem eles, o lead não é eliminado: entra um aviso e o campo fica como
pendência (TODO). A fonte gratuita já usada no painel é a BrasilAPI
(https://brasilapi.com.br/api/cnpj/v1/), a mesma de auditoria_cnpj.py.
"""
import re
import unicodedata
from datetime import date, datetime

from campanhas import tem_site


CRITERIOS_PADRAO = {
    "nota_min": 4.0,
    "avaliacoes_min": 15,
    "exige_whatsapp": True,
    "sem_site": True,
    "cidade": "",
    "nicho": "",
    "idade_cnpj_anos": 3,  # só aplica se cnpj_inicio estiver preenchido
    "excluir_mei": True,    # só aplica se mei for True/False conhecido
}


def _norm(texto):
    s = unicodedata.normalize("NFD", str(texto or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().lower()


def _numero(valor, tipo=float):
    try:
        return tipo(valor)
    except (TypeError, ValueError):
        return None


def _data(valor):
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return valor
    texto = str(valor or "").strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, fmt).date()
        except ValueError:
            continue
    return None


def anos_de_atividade(inicio, hoje=None):
    inicio = _data(inicio)
    if not inicio:
        return None
    hoje = hoje or date.today()
    return (hoje - inicio).days / 365.25


def tem_whatsapp(lead):
    if lead.get("sem_whatsapp"):
        return False
    return bool(str(lead.get("whatsapp") or "").strip())


def criterios_de(extra=None):
    out = dict(CRITERIOS_PADRAO)
    if extra:
        for k, v in extra.items():
            if k in out and v is not None:
                out[k] = v
    return out


def avaliar_lead(lead, criterios=None, hoje=None):
    """Devolve {passou, cortes, avisos}. Não envia mensagem e não muda status."""
    c = criterios_de(criterios)
    cortes, avisos = [], []
    nome = lead.get("nome") or "Empresa"

    nota = _numero(lead.get("nota"))
    if nota is None:
        cortes.append("sem nota no Google")
    elif nota < c["nota_min"]:
        cortes.append(f"nota {str(nota).replace('.', ',')} abaixo de {str(c['nota_min']).replace('.', ',')}")

    aval = _numero(lead.get("avaliacoes"), int)
    if aval is None:
        cortes.append("sem número de avaliações")
    elif aval < c["avaliacoes_min"]:
        cortes.append(f"{aval} avaliações (mínimo {c['avaliacoes_min']})")

    if c["exige_whatsapp"] and not tem_whatsapp(lead):
        cortes.append("sem WhatsApp")

    if c["sem_site"] and tem_site(lead):
        site = lead.get("site") or "site próprio"
        cortes.append(f"já tem site ({site})")

    cidade_filtro = (c.get("cidade") or "").strip()
    if cidade_filtro:
        cidade_lead = lead.get("cidade") or ""
        if not _norm(cidade_lead):
            cortes.append(f"cidade não informada (filtro: {cidade_filtro})")
        elif _norm(cidade_filtro) not in _norm(cidade_lead) and _norm(cidade_lead) not in _norm(cidade_filtro):
            cortes.append(f"cidade {cidade_lead} fora de {cidade_filtro}")

    nicho_filtro = (c.get("nicho") or "").strip()
    if nicho_filtro:
        alvo = " ".join(str(lead.get(k) or "") for k in ("categoria", "nicho"))
        if not _norm(alvo) or _norm(nicho_filtro) not in _norm(alvo):
            cortes.append(f"fora do nicho {nicho_filtro}")

    # CNPJ / MEI: só cortam com dado preenchido. Sem dado, aviso + TODO.
    inicio = lead.get("cnpj_inicio") or lead.get("data_abertura")
    idade = anos_de_atividade(inicio, hoje=hoje)
    minimo = c.get("idade_cnpj_anos")
    if minimo:
        if idade is None:
            avisos.append("idade do CNPJ não verificada (preencha cnpj_inicio ou consulte a BrasilAPI)")
        elif idade < float(minimo):
            cortes.append(f"CNPJ com {idade:.1f} anos (mínimo {minimo})".replace(".", ","))

    if c.get("excluir_mei"):
        mei = lead.get("mei")
        if mei is True:
            cortes.append("marcado como MEI")
        elif mei is False:
            pass
        else:
            avisos.append("flag MEI não verificada (campo opcional; consulte a BrasilAPI se houver CNPJ)")

    return {"id": lead.get("id"), "nome": nome, "passou": not cortes,
            "cortes": cortes, "avisos": avisos, "criterios": c}


def filtrar_leads(lista, criterios=None, hoje=None):
    resultados = [avaliar_lead(l, criterios, hoje=hoje) for l in lista]
    return {
        "aprovados": [r for r in resultados if r["passou"]],
        "cortados": [r for r in resultados if not r["passou"]],
        "total": len(resultados),
        "criterios": criterios_de(criterios),
    }


def aplicar_resultado(lead, resultado, registrar=None):
    """Grava o motivo do corte (ou da aprovação) no lead. Não envia mensagem."""
    lead["filtro_lote"] = {
        "em": datetime.now().isoformat(timespec="seconds"),
        "passou": resultado["passou"],
        "cortes": list(resultado["cortes"]),
        "avisos": list(resultado["avisos"]),
    }
    if registrar:
        if resultado["cortes"]:
            registrar(lead, "nota", "Filtro de lote: cortado — " + "; ".join(resultado["cortes"]))
        else:
            aviso = (" Avisos: " + "; ".join(resultado["avisos"])) if resultado["avisos"] else ""
            registrar(lead, "nota", "Filtro de lote: aprovado." + aviso)
    return lead


def extrair_cadastro(dados):
    """Traduz a resposta da BrasilAPI (ou equivalente) para os campos opcionais do lead."""
    if not isinstance(dados, dict):
        return {}
    mei = dados.get("opcao_pelo_mei")
    if mei is None and str(dados.get("porte") or dados.get("descricao_porte") or "").upper() == "MEI":
        mei = True
    return {
        "cnpj": re.sub(r"\D", "", str(dados.get("cnpj") or "")) or None,
        "cnpj_inicio": (str(dados.get("data_inicio_atividade") or "")[:10] or None),
        "mei": bool(mei) if mei is not None else None,
        "razao_social": (str(dados.get("razao_social") or "")[:180] or None),
    }


def enriquecer_cadastro(lead, consultar=None):
    """Preenche cnpj_inicio e mei se houver CNPJ e uma função de consulta.

    Sem CNPJ ou sem consulta, só registra a pendência. Não corta o lead daqui.
    `consultar(cnpj)` deve devolver o dicionário da BrasilAPI (ou None).
    """
    cnpj = re.sub(r"\D", "", str(lead.get("cnpj") or ""))
    pendencia = ("TODO: informar o CNPJ e consultar a BrasilAPI "
                 "(painel/auditoria_cnpj.py, fonte gratuita) para preencher "
                 "cnpj_inicio e mei. Sem esses campos, idade e MEI não eliminam o lead.")
    if len(cnpj) != 14 or consultar is None:
        lead["cadastro_pendente"] = pendencia
        return {"ok": False, "motivo": "sem_cnpj" if len(cnpj) != 14 else "sem_consulta",
                "todo": pendencia}
    dados = consultar(cnpj)
    campos = extrair_cadastro(dados or {})
    if not campos.get("cnpj_inicio") and campos.get("mei") is None:
        lead["cadastro_pendente"] = pendencia
        return {"ok": False, "motivo": "fonte_sem_dados", "todo": pendencia}
    if campos.get("cnpj"):
        lead["cnpj"] = campos["cnpj"]
    if campos.get("cnpj_inicio"):
        lead["cnpj_inicio"] = campos["cnpj_inicio"]
    if campos.get("mei") is not None:
        lead["mei"] = campos["mei"]
    lead.pop("cadastro_pendente", None)
    return {"ok": True, "campos": campos}
