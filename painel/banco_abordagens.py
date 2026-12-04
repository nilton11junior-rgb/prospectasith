"""Banco de Abordagens SITH.IA: carrega banco_abordagens.json e escolhe mensagens e exemplos por situação.

O JSON vem do Cofre de Abordagens adaptado às regras do Star-Lord (playbook v1.4). Aqui ficam só duas regras de segurança
que valem para tudo que sai sozinho:
  1. entrada marcada deve_escalar, requer_condicao, bloqueado_ate ou depende_aprovacao_nilton NUNCA sai automática
     (nem como template, nem como exemplo para a IA);
  2. só sai automática a entrada do Star-Lord, no WhatsApp, e cujas variáveis o Prospecta sabe preencher.
Sem dependência de outros módulos do painel (o roteiros.py importa este arquivo ao carregar).
"""
import json, os, re, unicodedata

ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "banco_abordagens.json")

BLOQUEIOS = ("deve_escalar", "requer_condicao", "bloqueado_ate", "depende_aprovacao_nilton")

# variáveis que campanhas.preenche() resolve sozinha (nativas + pessoa, observacao, horario1/2 + contexto do follow-up)
PREENCHIVEIS = {"nome", "cidade", "bairro", "categoria", "nota", "avaliacoes", "elogio", "gancho", "saudacao",
                "pessoa", "observacao", "horario1", "horario2", "dia_semana", "assunto", "assunto_3_palavras"}

_cache = {}


def banco():
    if not _cache:
        with open(ARQ, encoding="utf-8") as f:
            dados = json.load(f)
        _cache["meta"] = dados.get("meta") or {}
        _cache["entradas"] = dados["entradas"]
        _cache["por_id"] = {e["id"]: e for e in dados["entradas"]}
        _cache["bloqueados"] = {norma(t) for e in dados["entradas"] if not automatica(e) for t in textos(e)}
    return _cache


def entradas():
    return banco()["entradas"]


def por_id(i):
    return banco()["por_id"].get(i)


def textos(e):
    return [e["mensagem"]] + list(e.get("variacoes") or [])


def automatica(e):
    """Pode sair sem ninguém aprovar? (Star-Lord, WhatsApp, nenhuma trava.)"""
    return e.get("quem_envia") == "star-lord" and e.get("canal") == "whatsapp" and not any(e.get(k) for k in BLOQUEIOS)


def norma(t):
    t = unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t).strip()


def variaveis(texto):
    return set(re.findall(r"\{(\w+)\}", texto or ""))


def bloqueado(texto):
    """True se o texto é (ou começa igual a) uma mensagem de entrada que não pode sair automática."""
    n = norma(texto)
    return any(n == b or (len(b) > 40 and n.startswith(b[:60])) for b in banco()["bloqueados"])


def variantes_automaticas(ids, maximo=6):
    """Textos (mensagem + variações) das entradas que podem sair sozinhas e só usam variáveis que o Prospecta preenche."""
    out = []
    for i in ids:
        e = por_id(i)
        if not e or not automatica(e):
            continue
        for t in textos(e):
            if variaveis(t) <= PREENCHIVEIS and t not in out:
                out.append(t)
    return out[:maximo]


# ─── escolha de exemplos para a IA da conversa ──────────────────────────────────────────────────────────────────────

_MENSAGEM_SIM = r"\b(pode (falar|sim|ser)|pode mandar|fala( ai| aí)?|quero (ver|saber)|me conta|diga|claro|vamos)\b"
REGRAS = [  # (padrão no texto normalizado do lead, rótulo, ids)
    (r"(voce|vc|tu) (e|eh) (um |uma )?(robo|bot|ia\b|inteligencia artificial|maquina)|e (um )?(robo|bot)\b|e uma ia\b|atendimento (e )?(feito )?(por|com) ia",
     "pergunta se é robô", ["OBJ-07"]),
    (r"golpe|quem (e|eh) (voce|vc)|quem esta falando|que empresa|de onde (voce|vc|voces)?.*(numero|contato)|onde (pegou|conseguiu|achou) (meu|o) (numero|contato)",
     "desconfiança / quem é você", ["OBJ-06", "OBJ-05"]),
    (r"\b(quanto|preco|valor|custa|custo|orcamento|investimento|tabela|mensalidade)\b", "pergunta de preço",
     ["PRE-00", "PRE-10", "PRE-11", "PRE-32", "PRE-33"]),
    (r"vou pensar|deixa eu (ver|pensar)|falar com (meu|minha) (socio|socia|marido|esposa|contador)|preciso ver", "vou pensar", ["OBJ-01", "REV-01"]),
    (r"ja (tenho|temos|possuo|contratei|tem alguem)|tenho (site|quem cuide|alguem)", "já tenho", ["OBJ-02"]),
    (r"manda (por )?(e-?mail|email|depois)|me (manda|envia|envie)|envia (por|pro) (e-?mail|email)", "manda por e-mail", ["OBJ-03", "OBJ-16"]),
    (r"sem tempo|nao tenho tempo|muito corrido|estou ocupad|to ocupad|agora nao (da|posso)", "sem tempo", ["OBJ-04", "RES-06"]),
    (r"feito com ia|usa ia\b|inteligencia artificial|chatgpt (faz|que)", "pergunta sobre IA no trabalho", ["OBJ-08"]),
    (r"sem interesse|nao tenho interesse", "sem interesse", ["OBJ-09"]),
    (r"me chama (depois|mais tarde)|mes que vem|semana que vem|mais pra frente|mais pro final", "me chama depois", ["OBJ-10"]),
    (r"eu mesmo|eu faco|faco sozinho|canva|de graca|gratuito|ferramenta", "faço eu mesmo", ["OBJ-11"]),
    (r"ja tentei|nao deu certo|nao funcionou|ja contratei", "já tentei", ["OBJ-12"]),
    (r"o que (voces )?(fazem|vendem|oferecem)|que servico|como assim", "o que vocês fazem", ["OBJ-13", "RES-08"]),
    (r"\bcaro\b|sem (dinheiro|verba|grana)|apertad", "tá caro", ["OBJ-14", "PRE-33"]),
    (r"nao preciso|nao (uso|quero) (site|instagram)", "não preciso", ["OBJ-15"]),
    (r"indicacao|indicaram|boca a boca", "disse indicação", ["RES-01"]),
    (r"sou (eu|o dono|a dona|o responsavel|a responsavel)|(eu )?que (cuido|resolvo|decido)", "sou eu / sou o dono", ["RES-04", "DIS-01"]),
    (r"nao sou (o|a) (responsavel|dono|dona)|nao e comigo|(outra|outro) (pessoa|setor)|falar com o responsavel", "não é o responsável", ["RES-05"]),
    (_MENSAGEM_SIM, "topou ouvir / convite aberto", ["RES-03", "MAR-01"]),
    (r"(segunda|terca|quarta|quinta|sexta|amanha|hoje)\b|\b\d{1,2}\s?(h|hs|:)", "citou horário", ["MAR-03", "MAR-01"]),
    (r"tudo (bem|certo|bom|joia|tranquilo).*(e (voce|vc|ai|voces)|\?)|e (voce|vc|ai)\??$", "resposta social", ["SAU-05"]),
]
POR_SEGMENTO = {  # gancho depois da resposta, por situação digital da empresa
    "sem_presenca": ["GAN-04", "OFE-01", "GAN-02", "GAN-06"], "so_instagram": ["GAN-04", "OFE-01", "GAN-06", "GAN-02"],
    "site_sem_instagram": ["GAN-04", "OFE-05", "OFE-03", "GAN-06"], "site_e_instagram": ["GAN-04", "OFE-04", "OFE-08", "GAN-06"],
    "reputacao": ["GAN-06", "GAN-04", "GAN-01"], None: ["GAN-04", "GAN-06", "GAN-01", "GAN-02"]}
PRECO_POR_SEGMENTO = {"sem_presenca": ["PRE-00", "PRE-10", "PRE-11"], "so_instagram": ["PRE-00", "PRE-11", "PRE-10"],
                      "site_sem_instagram": ["PRE-00", "PRE-20", "PRE-11"], "site_e_instagram": ["PRE-00", "PRE-14", "PRE-15"]}
CHATBOT = ["BOT-01", "BOT-02", "BOT-03", "BOT-05", "BOT-07"]
DISCOVERY = ["DIS-01", "DIS-02", "DIS-03", "DIS-04", "MAR-01"]
_PARADAS = {"servicos", "servico", "clinica", "clinicas", "loja", "lojas", "centro", "empresa", "empresas", "para", "dentro",
            "consultorio", "consultorios", "estudio", "espaco", "salao", "saloes", "casa", "casas", "profissionais"}


_SINONIMOS = {"denti": "odont", "cabel": "belez", "manic": "nail", "esmal": "nail", "psico": "psico"}


def _radicais(s):
    n = norma(s)
    r = {p[:5] for p in re.findall(r"[a-z]{4,}", n) if p not in _PARADAS}
    return r | {_SINONIMOS[x] for x in r if x in _SINONIMOS}


def nicho_do_lead(l):
    """Entrada GN-xxx cujo nicho mais se parece com a categoria do Maps do lead (ou None)."""
    alvo = _radicais(l.get("categoria") or "")
    if not alvo:
        return None
    melhor, pontos = None, 0
    for e in entradas():
        if e["situacao"] != "gancho_por_nicho":
            continue
        p = len(alvo & _radicais(e["nicho_oferta"]))
        if p > pontos:
            melhor, pontos = e, p
    return melhor


def classifica(l, c, segmento=None):
    """(rótulo da situação, ids sugeridos) pela última mensagem do lead e pelo estágio da conversa."""
    msgs = (c or {}).get("msgs") or []
    ultima = ""
    for m in reversed(msgs):
        if m.get("de") == "lead":
            ultima = norma(m.get("txt"))
            break
    if (c or {}).get("parece_bot"):
        return "interlocutor parece chatbot", list(CHATBOT)
    for padrao, rotulo, ids in REGRAS:
        if ultima and re.search(padrao, ultima):
            if rotulo == "pergunta de preço" and segmento in PRECO_POR_SEGMENTO:
                return rotulo, PRECO_POR_SEGMENTO[segmento] + ["PRE-33"]
            return rotulo, list(ids)
    nossas = [m for m in msgs if m.get("de") in ("ia", "eu")]
    if not nossas:  # só o D0 saiu: primeira resposta do lead = hora do gancho
        return "primeira resposta ao D0 (hora do gancho)", POR_SEGMENTO.get(segmento) or POR_SEGMENTO[None]
    return "conversa em andamento (discovery e convite de 15 min)", list(DISCOVERY)


def exemplos(l, c, preenche, segmento=None, n=4):
    """3 a 5 exemplos do banco (texto já com os dados do lead) para a IA usar só como guia de tom e estrutura."""
    rotulo, ids = classifica(l, c, segmento)
    if "gancho" in rotulo:
        g = nicho_do_lead(l)
        if g:
            ids = [ids[0], g["id"]] + ids[1:]
    for extra in ("RES-03", "MAR-01", "DIS-01"):  # garante o mínimo de 3
        if extra not in ids:
            ids.append(extra)
    out, vistos = [], set()
    for i in ids:
        e = por_id(i)
        if not e or not automatica(e) or i in vistos:
            continue
        vistos.add(i)
        out.append((e["id"], e["nicho_oferta"], preenche(e["mensagem"], l, fallback=False)))
        if len(out) >= min(5, max(3, n)):
            break
    return rotulo, out


def bloco_exemplos(l, c, preenche, segmento=None, n=4):
    rotulo, itens = exemplos(l, c, preenche, segmento, n)
    if not itens:
        return ""
    linhas = "\n".join(f"- [{i} · {t}] {txt}" for i, t, txt in itens)
    return (f"EXEMPLOS DO BANCO DE ABORDAGENS (situação provável: {rotulo}). Use só como guia de tom e de estrutura: não copie "
            f"literalmente, adapte ao que o lead acabou de dizer, e se um campo {{entre chaves}} estiver sem dado, não invente: "
            f"pergunte ou deixe de fora.\n{linhas}\n\n")
