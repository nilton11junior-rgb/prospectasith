"""Segmentos por situação digital da empresa e montagem das mensagens (variáveis e rodízio)."""
import random, re
from datetime import datetime
from estado import config
from agenda import BR, fmt_slot, proximos_slots


REDES = ("instagram.com", "facebook.com", "wa.me", "whatsapp.com", "linktr.ee")


def tem_site(l):
    s = (l.get("site") or "").lower()
    return bool(s) and not any(h in s for h in REDES)


def tem_instagram(l):
    return bool(l.get("instagram")) or "instagram.com" in (l.get("site") or "").lower()


def reputacao_baixa(l):
    return 0 < (l.get("nota") or 0) < 4.0 and (l.get("avaliacoes") or 0) >= 5


# ordem = prioridade: o lead cai no primeiro segmento LIGADO cuja regra bate
SEGMENTOS = {
    "reputacao": {"nome": "Nota baixa no Google", "regra": reputacao_baixa,
                  "descricao": "Nota abaixo de 4,0 com 5+ avaliações. Abordagem sobre atendimento e reputação, sem citar a nota."},
    "sem_presenca": {"nome": "Sem site e sem Instagram", "regra": lambda l: not tem_site(l) and not tem_instagram(l),
                     "descricao": "Só aparece no Google Maps. Quem procura não acha mais nada sobre a empresa."},
    "so_instagram": {"nome": "Só Instagram, sem site", "regra": lambda l: not tem_site(l) and tem_instagram(l),
                     "descricao": "Tem Instagram mas nenhum site: depende do algoritmo e perde quem pesquisa no Google."},
    "site_sem_instagram": {"nome": "Tem site, sem Instagram", "regra": lambda l: tem_site(l) and not tem_instagram(l),
                           "descricao": "Tem site, mas sem rede social ativa encontrada. Oportunidade de conteúdo e captação."},
    "site_e_instagram": {"nome": "Tem site e Instagram", "regra": lambda l: tem_site(l) and tem_instagram(l),
                         "descricao": "Presença completa. Foco em converter mais: automação, atendimento com IA, landing page."},
}


def segmento_de(l, so_ativos=True):
    for sid, s in SEGMENTOS.items():
        if so_ativos and not config["campanhas"].get(sid, {}).get("ativo"):
            continue
        try:
            if s["regra"](l):
                return sid
        except Exception:
            continue
    return None


def saudacao(agora=None):
    """Pelo relógio de Brasília: bom dia até 11h59, boa tarde até 17h59, boa noite só a partir das 18h. As janelas de envio
    do disparo (disparo.na_janela) terminam às 18h, então 'Boa noite' nunca sai dentro delas."""
    h = (agora or datetime.now(BR)).hour
    return "Bom dia" if h < 12 else "Boa tarde" if h < 18 else "Boa noite"


_TITULOS = {"dr", "dr.", "dra", "dra.", "doutor", "doutora", "prof", "prof.", "profa", "profa."}


def primeiro_nome(pessoa):
    """'maria silva' -> 'Maria'; 'Dr. lucas martins' -> 'Dr. Lucas'. Vazio se não houver nome utilizável."""
    partes = re.sub(r"[^\wÀ-ÿ.\- ]", "", str(pessoa or "")).split()[:2]
    if not partes:
        return ""
    if partes[0].lower() in _TITULOS and len(partes) > 1:
        nome = f"{partes[0].capitalize()} {partes[1].capitalize()}"
    else:
        nome = partes[0].capitalize() if partes[0].islower() or partes[0].isupper() else partes[0]
    return nome[:30]


_DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def dia_da_semana(ts):
    """'segunda', 'terça'... do timestamp (Brasília), para 'tinha te dado um oi na {dia_semana}'."""
    return _DIAS_SEMANA[datetime.fromtimestamp(ts, BR).weekday()]


def nome_curto(nome):
    """'Litoral Tec Ar - Vendas, Instalação e Manutenção' -> 'Litoral Tec Ar'; nomes em CAIXA ALTA viram Título."""
    n = re.split(r"\s+[-|–—:]\s+|\s*\|\s*", nome or "")[0].strip() or (nome or "")
    if n.isupper() and len(n) > 4:
        # 1ª palavra curta costuma ser sigla da marca (RD, IMS, M.E.R): mantém
        n = " ".join(p if i == 0 and len(p) <= 5 else p.capitalize() for i, p in enumerate(n.split()))
        n = re.sub(r"(?<= )(De|Da|Do|Das|Dos|E)(?= )", lambda m: m.group(0).lower(), n)
    return n


# 1ª palavra do nome que pede artigo masculino ("o Consultório", "do Hospital"); o resto fica "a" (a empresa)
_MASCULINOS = {"hospital", "consultorio", "espaco", "instituto", "centro", "center", "dr", "doutor", "dentista",
               "pet", "petshop", "studio", "estudio", "escritorio", "salao", "laboratorio", "grupo", "atelie", "spa",
               "hotel", "restaurante", "bar", "posto", "mercado", "supermercado", "ponto", "mundo", "cantinho",
               "recanto", "nucleo", "complexo", "ambulatorio", "auto", "box", "galpao", "armazem", "emporio"}


def artigo(nome):
    import unicodedata
    p = (nome or "").split()
    palavra = unicodedata.normalize("NFD", p[0] if p else "").encode("ascii", "ignore").decode().lower().strip(".ª")
    return "o" if palavra in _MASCULINOS else "a"


def preenche(texto, l, extras=None, fallback=True):
    """Troca as {variáveis} pelos dados do lead. Variáveis novas do banco de abordagens, com fallback seguro:
    {pessoa} (campo pessoa do lead; sem ele vira 'pessoal da/do {nome}' e 'com você' vira 'com vocês'), {observacao} (campo
    observacao; sem ele, frase neutra), {horario1}/{horario2} (2 horários livres da agenda; sem eles NÃO se inventa horário: ficam literais e o disparo troca o texto)
    e, via extras, {dia_semana}, {assunto}, {assunto_3_palavras}. Com fallback=False as que faltam ficam literais (uso em
    exemplos para a IA)."""
    extras = extras or {}
    nota, aval = l.get("nota") or 0, l.get("avaliacoes") or 0
    # {elogio}: só elogia o que é verdade; vazio para nota mediana (o texto continua natural sem ele)
    elogio = (" com ótimas avaliações" if nota >= 4.6 and aval >= 15 else
              " com boas avaliações" if nota >= 4.2 and aval >= 5 else "")
    cidade = l.get("cidade") or "sua cidade"
    nome = nome_curto(l.get("nome"))
    a = artigo(nome)
    # {gancho}: 1ª frase do elogio; cita as avaliações só quando a nota sustenta (senão fica neutro)
    gancho = (f"Vi que {a} {nome} tem ótimas avaliações no Google." if nota >= 4.6 and aval >= 15 else
              f"Vi que {a} {nome} tem boas avaliações no Google." if nota >= 4.2 and aval >= 5 else
              f"Vi {a} {nome} aqui no Google.")
    pessoa = primeiro_nome(l.get("pessoa"))
    if "{pessoa}" in texto:
        if pessoa:
            texto = texto.replace("{pessoa}", pessoa)
        elif fallback:
            texto = re.sub(r"(^|[.!?]\s+|\n)\{pessoa\}", r"\1Pessoal da {nome}", texto).replace("{pessoa}", "pessoal da {nome}")
            texto = texto.replace("com você", "com vocês")
    observ = re.sub(r"\s+", " ", str(l.get("observacao") or "")).strip(" .")[:300]
    if "{observacao}" in texto and (observ or fallback):
        texto = texto.replace("{observacao}", observ or "dá para melhorar a presença online d{a} {nome}".replace("{a}", a))
    if "{horario1}" in texto or "{horario2}" in texto:
        h1, h2 = extras.get("horario1"), extras.get("horario2")
        if not (h1 and h2):
            try:
                livres = [fmt_slot(s) for s in proximos_slots(2)]
            except Exception:
                livres = []
            h1, h2 = (livres + [None, None])[:2] if len(livres) >= 2 else (None, None)
        if h1 and h2:
            texto = texto.replace("{horario1}", h1).replace("{horario2}", h2)
        # sem 2 horários livres de verdade não se inventa horário: a variável fica e o disparo recusa/troca o texto
    for chave, padrao in (("dia_semana", "semana"), ("assunto", "presença online"), ("assunto_3_palavras", "presença online")):
        if "{" + chave + "}" in texto and (extras.get(chave) or fallback):
            texto = texto.replace("{" + chave + "}", str(extras.get(chave) or padrao))
    if a == "o":  # os roteiros escrevem "a/da/na {nome}"; concorda com o nome masculino
        texto = re.sub(r"\b(d|n)a \{nome\}", r"\1o {nome}", texto)
        texto = re.sub(r"(^|[\s(])a \{nome\}", r"\1o {nome}", texto)
        texto = re.sub(r"(^|[\s(])A \{nome\}", r"\1O {nome}", texto)
    out = (texto.replace("{gancho}", gancho).replace("{nome}", nome).replace("{cidade}", cidade).replace("{bairro}", l.get("bairro") or cidade)
           .replace("{categoria}", (l.get("categoria") or "empresas").lower()).replace("{nota}", str(nota).replace(".", ","))
           .replace("{avaliacoes}", str(aval)).replace("{elogio}", elogio).replace("{saudacao}", saudacao()))
    return re.sub(r"[ \t]+", " ", out).strip()


def variaveis_sobrando(texto):
    """Variáveis {assim} que ficaram sem valor depois do preenche (o disparo não envia texto com sobra)."""
    return re.findall(r"\{\w+\}", texto or "")


_ultima_variante = {}


def escolhe_variante(chave, variantes):
    """Rodízio: nunca repete a mesma variação seguida (textos idênticos em massa chamam atenção do WhatsApp)."""
    i = _ultima_variante.get(chave, -1)
    opcoes = [j for j in range(len(variantes)) if j != i] or [0]
    j = random.choice(opcoes)
    _ultima_variante[chave] = j
    return variantes[j]
