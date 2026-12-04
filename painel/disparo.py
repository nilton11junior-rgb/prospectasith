"""Disparo automático da primeira mensagem e follow-ups, com limites para não ser bloqueado."""
import random, time, zlib
from datetime import datetime
from estado import ARQ_ENVIOS, _grava, config, conversas, envios, leads, lock, pendentes_ia, registrar, salvar_leads
from campanhas import dia_da_semana, escolhe_variante, preenche, segmento_de, variaveis_sobrando
import banco_abordagens
from agenda import BR
from whatsapp import salvar_conversas, wa_enviar, wa_status
from agente import ia_responder, primeira_mensagem


def elegiveis(segmento=None):
    """Leads novos com WhatsApp que caem num segmento LIGADO (ou no segmento pedido)."""
    ae = config["auto_envio"]
    filtro = set(ae.get("buscas") or [])
    with lock:
        com_conversa = {c["lead_id"] for c in conversas.values()}
        ls = [l for l in leads.values() if l["status"] == "novo" and l.get("whatsapp") and not l.get("optout")
              and not l.get("sem_whatsapp") and not l.get("fechado") and l["id"] not in com_conversa
              and (not filtro or filtro & set(l.get("buscas") or []))
              and (segmento_de(l) == segmento if segmento else segmento_de(l))]
    # mais promissores primeiro: nota ponderada pelo nº de avaliações
    import math
    return sorted(ls, key=lambda l: -(l.get("nota") or 0) * math.log10((l.get("avaliacoes") or 0) + 1))


def _espera(chave, minimo, maximo):
    """Valor estável (sempre o mesmo para a mesma chave) entre minimo e maximo: espalha os toques sem sortear a cada volta."""
    minimo, maximo = float(minimo), max(float(minimo), float(maximo))
    return minimo + (zlib.crc32(chave.encode()) % 1000) / 1000.0 * (maximo - minimo)


def proximo_followup():
    """(conversa, lead, índice) do follow-up vencido mais antigo; só para quem nunca respondeu.
    Índice 0 = D3 a D5, 1 = encerramento D7 a D10 (dias e dias_max do config; o dia exato de cada conversa é estável).
    Sempre pelo menos 2 dias depois da nossa última mensagem."""
    fu = config["followup"]
    if not fu.get("ativo"):
        return None
    dias, dmax, agora, melhor = fu.get("dias") or [], fu.get("dias_max") or [], time.time(), None
    with lock:
        for c in conversas.values():
            l = leads.get(c["lead_id"])
            k = c.get("followups", 0)
            if not l or k >= len(dias) or k >= len(fu["variantes"]) or not fu["variantes"][k]:
                continue
            if l.get("optout") or l["status"] != "contatado" or not c["msgs"]:
                continue
            if any(m["de"] == "lead" for m in c["msgs"]) or c["msgs"][0]["de"] == "lead":
                continue
            fim = dmax[k] if k < len(dmax) else dias[k]
            vence = c["msgs"][0]["t"] + _espera(f"{c.get('numero') or c['lead_id']}:{k}", dias[k], fim) * 86400
            vence = max(vence, c["msgs"][-1]["t"] + 2 * 86400)
            if vence <= agora and (not melhor or vence < melhor[0]):
                melhor = (vence, c, l, k)
    return melhor[1:] if melhor else None


def proximo_esfriado():
    """(conversa, lead) de fio que JÁ respondeu e esfriou: a nossa última mensagem (da IA ou do disparo) tem de 48 h até
    'horas_max' e o lead não escreveu depois. Um toque automático por conversa; nunca se o Nilton assumiu (c['ia'] desligada),
    se parece chatbot, se há reunião marcada ou se o lead está fechado/descartado/pediu para parar."""
    fu = config["followup"]
    es = fu.get("esfriado") or {}
    if not fu.get("ativo") or not es.get("ativo") or not es.get("variantes"):
        return None
    h0, h1, agora, melhor = float(es.get("horas", 48)), float(es.get("horas_max", 120)), time.time(), None
    with lock:
        for c in conversas.values():
            l = leads.get(c["lead_id"])
            if not l or not c.get("ia") or c.get("f48", 0) >= 1 or c.get("parece_bot") or not c["msgs"]:
                continue
            if l.get("optout") or l.get("reuniao") or l["status"] != "respondeu":
                continue
            ultima = c["msgs"][-1]
            if ultima["de"] not in ("ia", "auto", "followup") or not any(m["de"] == "lead" for m in c["msgs"]):
                continue
            horas = (agora - ultima["t"]) / 3600
            if h0 <= horas <= h1 and (not melhor or ultima["t"] < melhor[0]):
                melhor = (ultima["t"], c, l)
    return melhor[1:] if melhor else None


def texto_automatico(variantes, chave, l, extras=None):
    """Escolhe (rodízio) uma variação que pode sair sozinha e fica sem variável sobrando. Levanta ValueError se nenhuma serve:
    texto de entrada deve_escalar/requer_condicao do banco nunca sai, e horário só entra se a agenda tiver 2 livres."""
    opcoes = [v for v in variantes if v.strip() and not banco_abordagens.bloqueado(v)]
    for _ in range(len(opcoes)):
        texto = preenche(escolhe_variante(chave, opcoes), l, extras)
        if not variaveis_sobrando(texto):
            return texto
    raise ValueError("nenhum texto liberado para envio automático (variável sem dado ou texto bloqueado)")


def na_janela(ae, agora=None):
    """Dia útil e dentro da janela configurada E das janelas do playbook (9h às 12h e 14h às 18h, Brasília):
    sem abordagem no almoço nem à noite (por isso 'Boa noite' nunca sai de dentro da janela)."""
    agora = agora or datetime.now(BR)
    hm = agora.strftime("%H:%M")
    no_playbook = ("09:00" <= hm < "12:00") or ("14:00" <= hm < "18:00")
    return agora.weekday() in ae["dias"] and ae["hora_ini"] <= hm < ae["hora_fim"] and no_playbook


def disparador():
    while True:
        time.sleep(20)
        try:
            ae = config["auto_envio"]
            hoje = datetime.now(BR).strftime("%Y-%m-%d")
            if envios["dia"] != hoje:
                envios.update(dia=hoje, n=0)
            if not ae.get("ativo") or not na_janela(ae) or envios["n"] >= int(ae["limite_dia"]) or time.time() < envios["proximo"]:
                continue
            if wa_status()["conexao"] != "conectado":
                continue
            # prioridade: quem já respondeu e esfriou (48 h), depois follow-up de quem não respondeu, depois contato novo
            esf = proximo_esfriado()
            if esf:
                c, l = esf
                try:
                    texto = texto_automatico(config["followup"]["esfriado"]["variantes"], "f48", l,
                                             {"assunto": "presença online", "assunto_3_palavras": "presença online"})
                    wa_enviar(l, texto, de="followup", numero=c["numero"])
                    with lock:
                        c["f48"] = 1
                        registrar(l, "nota", "Retomada de 48 h enviada automaticamente (fio respondeu e esfriou)")
                    salvar_conversas(); salvar_leads()
                    envios["n"] += 1
                    envios["ultimo_erro"] = ""
                except ValueError as e:
                    with lock:
                        c["f48"] = 99
                        registrar(l, "nota", f"Retomada de 48 h cancelada: {e}")
                    salvar_conversas()
                    continue
                envios["proximo"] = time.time() + random.uniform(int(ae["intervalo_min"]), int(ae["intervalo_max"]))
                _grava(ARQ_ENVIOS, envios)
                continue
            fu = proximo_followup()
            if fu:
                c, l, k = fu
                try:
                    texto = texto_automatico(config["followup"]["variantes"][k], f"fu{k}", l,
                                             {"dia_semana": dia_da_semana(c["msgs"][0]["t"])})
                    wa_enviar(l, texto, de="followup", numero=c["numero"])
                    with lock:
                        c["followups"] = k + 1
                        registrar(l, "nota", f"Follow-up {k + 1} enviado automaticamente" +
                                  (" (encerramento cordial: sem nova tentativa)" if k + 1 >= len(config["followup"]["dias"]) else ""))
                    salvar_conversas(); salvar_leads()
                    envios["n"] += 1
                    envios["ultimo_erro"] = ""
                except ValueError as e:
                    with lock:
                        c["followups"] = 99
                        registrar(l, "nota", f"Follow-up cancelado: {e}")
                    salvar_conversas()
                    continue
                envios["proximo"] = time.time() + random.uniform(int(ae["intervalo_min"]), int(ae["intervalo_max"]))
                _grava(ARQ_ENVIOS, envios)
                continue
            fila_l = elegiveis()
            if not fila_l:
                continue
            l = fila_l[0]
            try:
                wa_enviar(l, primeira_mensagem(l), de="auto")
                with lock:
                    l["segmento_envio"] = segmento_de(l) or segmento_de(l, so_ativos=False)
                envios["n"] += 1
                envios["ultimo_erro"] = ""
            except ValueError as e:  # sem WhatsApp etc.: pula para o próximo sem gastar o intervalo
                with lock:
                    l["sem_whatsapp"] = True
                    registrar(l, "nota", f"Disparo automático pulou: {e}")
                salvar_leads()
                continue
            envios["proximo"] = time.time() + random.uniform(int(ae["intervalo_min"]), int(ae["intervalo_max"]))
        except Exception as e:
            envios["ultimo_erro"] = str(e)[:200]
            envios["proximo"] = time.time() + 300
        _grava(ARQ_ENVIOS, envios)


def respondedor():
    while True:
        time.sleep(3)
        agora = time.time()
        with lock:
            prontos = [n for n, t in pendentes_ia.items() if t <= agora]
            for n in prontos:
                del pendentes_ia[n]
        for n in prontos:
            try:
                ia_responder(n)
            except Exception as e:
                with lock:
                    c = conversas.get(n)
                    if c:
                        c["ia_erro"] = str(e)[:300]
                salvar_conversas()
