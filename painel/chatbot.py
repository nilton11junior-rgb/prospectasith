"""Detecção simples de chatbot na resposta do lead (menu, atendimento automático, resposta instantânea com texto pronto).

Playbook do Star-Lord: "Acontece muito. Não mandar o gancho para o robô; escolher 'falar com atendente' e pedir o responsável."
É heurística: errar para o lado de "parece robô" só faz a IA pedir um atendente, nunca descarta o lead.
"""
import re, unicodedata

SINAIS = [
    r"\b(digite|tecle|pressione|responda com|envie|marque)\s+(o\s+)?(numero\s+|n[o°º]\s*)?\d\b",
    r"\bop[cç][aã]o\b|\bop[cç][oõ]es\b|\b(escolha|selecione)\s+(uma|a|abaixo)\b",
    r"atendimento automat|mensagem automat|resposta automat|atendimento digital",
    r"assistente virtual|atendente virtual|chatbot|\bbot\b",
    r"\bmenu\b",
    r"hor[aá]rio de atendimento|fora do hor[aá]rio|no momento (nao )?(estamos|estou) (atendendo|disponivel)",
    r"bem[- ]vind[oa]s? (ao|a|aos|as|ao nosso)\b",
    r"(^|\n)\s*[1-9]\s*[-–.)]\s*\S.*\n\s*[1-9]\s*[-–.)]\s*\S",   # lista numerada de opções
    r"(^|\n)\s*[1-9]\s*(️⃣|\u20e3)",
]
_RE = [re.compile(p, re.I) for p in SINAIS]


def _norma(t):
    return unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().lower()


def parece_chatbot(texto, segundos=None, anterior=""):
    """True se o texto parece de robô: sinal de menu/automático, ou resposta instantânea (menos de 5 s) com texto longo e
    pronto, ou a mesma mensagem repetida."""
    n = _norma(texto)
    if not n.strip():
        return False
    if any(r.search(n) for r in _RE):
        return True
    if segundos is not None and 0 <= segundos < 5 and len(n) >= 80:
        return True
    return bool(anterior) and n.strip() == _norma(anterior).strip() and len(n) >= 20
