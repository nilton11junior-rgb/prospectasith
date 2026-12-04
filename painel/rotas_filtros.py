"""Rotas do filtro de lote e da prévia de site. Nenhuma delas dispara WhatsApp."""
import os
import re
from urllib.parse import unquote, urlparse, parse_qs

from estado import DADOS, buscas, leads, lock, registrar, salvar_leads
from filtros_lote import aplicar_resultado, enriquecer_cadastro, filtrar_leads
from previa import gerar, recusar_envio


def _lead(lid):
    l = leads.get(lid)
    if l is None:
        raise KeyError(lid)
    return l


def _ids_do_pedido(d):
    ids = list(d.get("ids") or [])
    bid = d.get("busca_id") or d.get("busca")
    if bid:
        b = buscas.get(bid)
        if b is None:
            raise ValueError("Busca não encontrada.")
        ids.extend(b.get("lead_ids") or [])
    # sem ids e sem busca: todos os leads da base
    if not ids and not bid:
        ids = list(leads.keys())
    vistos, out = set(), []
    for i in ids:
        if i in vistos or i not in leads:
            continue
        vistos.add(i)
        out.append(i)
    return out


def _criterios(d):
    c = {}
    for k in ("cidade", "nicho"):
        if d.get(k):
            c[k] = str(d[k]).strip()
    if "nota_min" in d:
        c["nota_min"] = float(d["nota_min"])
    if "avaliacoes_min" in d:
        c["avaliacoes_min"] = int(d["avaliacoes_min"])
    if "idade_cnpj_anos" in d:
        c["idade_cnpj_anos"] = float(d["idade_cnpj_anos"])
    for k in ("exige_whatsapp", "sem_site", "excluir_mei"):
        if k in d:
            c[k] = bool(d[k])
    return c or None


def _resumo_previa(lead):
    p = lead.get("previa") or {}
    if not p:
        return None
    return {k: p.get(k) for k in ("html", "png", "gerado_em", "enviada", "origem_png", "gancho")}


def _arquivo_seguro(lead, tipo):
    p = lead.get("previa") or {}
    rel = p.get("png" if tipo == "png" else "html")
    if not rel:
        return None
    caminho = os.path.realpath(os.path.join(DADOS, rel))
    raiz = os.path.realpath(DADOS)
    if caminho != raiz and not caminho.startswith(raiz + os.sep):
        return None
    if not os.path.isfile(caminho):
        return None
    return caminho


def atender(h, metodo, path):
    if metodo == "POST" and path == "/api/leads/filtrar":
        d = h._corpo()
        if not isinstance(d, dict):
            h._envia(400, {"erro": "Envie os critérios do lote."})
            return True
        try:
            with lock:
                ids = _ids_do_pedido(d)
                lista = [leads[i] for i in ids]
                lote = filtrar_leads(lista, _criterios(d))
                por_id = {r["id"]: r for r in lote["aprovados"] + lote["cortados"]}
                for l in lista:
                    aplicar_resultado(l, por_id[l["id"]], registrar=registrar)
                salvar_leads()
            h._envia(200, lote)
        except ValueError as e:
            h._envia(404, {"erro": str(e)})
        return True

    m = re.fullmatch(r"/api/leads/([^/]+)/cadastro", path)
    if m and metodo == "POST":
        d = h._corpo()
        if not isinstance(d, dict):
            h._envia(400, {"erro": "JSON inválido."})
            return True
        with lock:
            try:
                lead = _lead(unquote(m[1]))
            except KeyError:
                h._envia(404, {"erro": "Lead não encontrado."})
                return True
            if d.get("cnpj"):
                lead["cnpj"] = re.sub(r"\D", "", str(d["cnpj"]))
            if d.get("cnpj_inicio"):
                lead["cnpj_inicio"] = str(d["cnpj_inicio"])[:10]
            if "mei" in d and d["mei"] is not None:
                lead["mei"] = bool(d["mei"])
            resultado = {"ok": True, "manual": True}
            if d.get("consultar"):
                from auditoria_cnpj import _consulta
                resultado = enriquecer_cadastro(lead, consultar=_consulta)
            salvar_leads()
        h._envia(200, {"lead_id": lead["id"], "cnpj": lead.get("cnpj"), "cnpj_inicio": lead.get("cnpj_inicio"),
                       "mei": lead.get("mei"), "cadastro_pendente": lead.get("cadastro_pendente"), **resultado})
        return True

    if metodo == "POST" and path == "/api/leads/previas":
        d = h._corpo()
        if recusar_envio(d if isinstance(d, dict) else {}):
            h._envia(400, {"erro": recusar_envio(d)})
            return True
        if not isinstance(d, dict) or not d.get("ids"):
            h._envia(400, {"erro": "Informe os ids dos leads."})
            return True
        gerados, erros = [], []
        with lock:
            for lid in d["ids"]:
                lead = leads.get(lid)
                if not lead:
                    erros.append({"id": lid, "erro": "não encontrado"})
                    continue
                try:
                    info = gerar(lead)
                    registrar(lead, "nota", "Prévia de site gerada (não enviada).")
                    gerados.append({"id": lid, "previa": _resumo_previa(lead), "origem_png": info["origem_png"]})
                except Exception as e:
                    erros.append({"id": lid, "erro": str(e)})
            salvar_leads()
        h._envia(200, {"gerados": gerados, "erros": erros, "enviadas": 0})
        return True

    m = re.fullmatch(r"/api/leads/([^/]+)/previa(/arquivo)?", path)
    if not m:
        return False
    lid = unquote(m[1])
    arquivo = bool(m[2])
    with lock:
        lead = leads.get(lid)
        if lead is None:
            h._envia(404, {"erro": "Lead não encontrado."})
            return True
        if arquivo and metodo == "GET":
            qs = parse_qs(urlparse(h.path).query)
            tipo = (qs.get("tipo") or ["png"])[0]
            if tipo not in ("png", "html"):
                h._envia(400, {"erro": "tipo deve ser png ou html"})
                return True
            caminho = _arquivo_seguro(lead, tipo)
            if not caminho:
                h._envia(404, {"erro": "Prévia ainda não gerada."})
                return True
            with open(caminho, "rb") as f:
                dados = f.read()
            mime = "image/png" if tipo == "png" else "text/html; charset=utf-8"
            h._envia(200, dados, mime)
            return True
        if metodo == "GET":
            h._envia(200, {"item": _resumo_previa(lead), "gancho": (lead.get("previa") or {}).get("gancho")})
            return True
        if metodo == "POST":
            d = h._corpo()
            if recusar_envio(d if isinstance(d, dict) else {}):
                h._envia(400, {"erro": recusar_envio(d)})
                return True
            info = gerar(lead)
            registrar(lead, "nota", "Prévia de site gerada (não enviada).")
            salvar_leads()
            h._envia(201, {"item": _resumo_previa(lead), "origem_png": info["origem_png"]})
            return True
    h._envia(405, {"erro": "Método não permitido."})
    return True
