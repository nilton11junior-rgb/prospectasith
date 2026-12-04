"""Estratégia de vendas nas mensagens (playbook v1.4 + banco de abordagens): D0 só a saudação aprovada do Nilton, sem pitch, link
ou preço; follow-up D3-5 e D7-10 (mais 48 h em fio esfriado); IA com SPIN, "Sim ou Sim" e a regra do robô; migração que guarda os
textos antigos."""
import json, os, unittest
from testes_comum import TMP, app, campanhas, lead, reinicia
import roteiros

LEADS_DE_TESTE = [lead(nota=4.9, avaliacoes=50), lead(nota=4.3, avaliacoes=10), lead(nota=3.5, avaliacoes=30),
                  lead(nome="M.E.R CLIMATIZACAO E INSTALACAO DE AR CONDICIONADO", categoria="Prestador de serviços de climatização")]
PROIBIDO_NA_1A_MENSAGEM = ("http", "www.", "r$", "faço", "faco", "preço", "preco", "orçamento", "proposta", "oferta")


class PrimeiroContato(unittest.TestCase):
    def setUp(self):
        reinicia()

    def test_cada_segmento_tem_tres_variacoes(self):
        for sid, camp in roteiros.CAMPANHAS_PADRAO.items():
            self.assertGreaterEqual(len(camp["variantes"]), 3, sid)

    def test_d0_e_so_a_saudacao_aprovada(self):
        for sid, camp in roteiros.CAMPANHAS_PADRAO.items():
            for v in camp["variantes"]:
                for l in LEADS_DE_TESTE + [lead(pessoa="lucas martins")]:
                    texto = campanhas.preenche(v, l)
                    baixo = texto.lower()
                    self.assertNotIn("{", texto, f"{sid}: variável sobrando em {v!r}")
                    self.assertIn("aqui é o nilton, da sith.ia", baixo, f"{sid}: {texto!r}")
                    self.assertIn("tudo bem", baixo)
                    self.assertNotIn("por aqui está tudo bem", baixo)
                    self.assertLessEqual(len(texto), 160, f"{sid}: longa demais: {texto!r}")
                    self.assertFalse(any(ord(ch) > 0x2000 for ch in texto), f"{sid}: emoji em {texto!r}")
                    for palavra in PROIBIDO_NA_1A_MENSAGEM:
                        self.assertNotIn(palavra, baixo, f"{sid}: '{palavra}' em {texto!r}")

    def test_d0_com_e_sem_nome_da_pessoa(self):
        sem = campanhas.preenche("Oi, {pessoa}! Tudo bem com você?", lead())
        self.assertEqual(sem, "Oi, pessoal da Clínica Sorriso! Tudo bem com vocês?")
        com = campanhas.preenche("Oi, {pessoa}! Tudo bem com você?", lead(pessoa="maria souza"))
        self.assertEqual(com, "Oi, Maria! Tudo bem com você?")
        masc = campanhas.preenche("{pessoa}, tudo bem?", lead(nome="Consultório Dr. Wesley"))
        self.assertEqual(masc, "Pessoal do Consultório Dr. Wesley, tudo bem?")
        self.assertEqual(campanhas.preenche("Oi, {pessoa}", lead(pessoa="Dr. lucas martins")), "Oi, Dr. Lucas")

    def test_gancho_so_elogia_o_que_e_verdade(self):
        self.assertIn("ótimas avaliações no Google", campanhas.preenche("{gancho}", lead(nota=4.9, avaliacoes=50)))
        self.assertIn("boas avaliações no Google", campanhas.preenche("{gancho}", lead(nota=4.3, avaliacoes=10)))
        neutro = campanhas.preenche("{gancho}", lead(nota=3.5, avaliacoes=30))
        self.assertNotIn("avaliações", neutro)
        self.assertIn("Clínica Sorriso", neutro)

    def test_artigo_concorda_com_o_nome(self):
        # "Vi que a Consultório Dr. Wesley" e "o Instagram da Hospital Veterinário" pegam mal com o lead.
        casos = {"Consultório Odontológico Dr. Wesley Affonso": ("o ", "do "), "Hospital Veterinário Casa do Criador": ("o ", "do "),
                 "Espaço Pet": ("o ", "do "), "Instituto Malu Marconatto": ("o ", "do "), "Dr. Robert Ficker": ("o ", "do "),
                 "Clínica Sorriso": ("a ", "da "), "Dra. Sylvia Tiossi": ("a ", "da "), "Odonto Renew": ("a ", "da ")}
        for nome, (art, contr) in casos.items():
            l = lead(nome=nome, nota=4.9, avaliacoes=50)
            self.assertIn(f"Vi que {art}{nome}", campanhas.preenche("{gancho}", l))
            self.assertIn(f"Instagram {contr}{nome},", campanhas.preenche("Vi o Instagram da {nome}, legal?", l))
            self.assertIn(f"Achei {art}{nome} pelo", campanhas.preenche("Achei a {nome} pelo Google?", l))

    def test_segmentos_tem_banco_de_perguntas_spin(self):
        for sid, camp in roteiros.CAMPANHAS_PADRAO.items():
            for letra in ("S —", "P —", "I —", "N —"):
                self.assertIn(letra, camp["estrategia"], f"{sid} sem {letra}")


class FollowUp(unittest.TestCase):
    def test_sequencia_d3_a_d5_e_d7_a_d10(self):
        fu = roteiros.FOLLOWUP_PADRAO
        self.assertEqual((fu["dias"], fu["dias_max"]), ([3, 7], [5, 10]))   # D3 a D5 e encerramento D7 a D10
        self.assertEqual(len(fu["variantes"]), 2)
        for grupo in fu["variantes"]:
            self.assertGreaterEqual(len(grupo), 3)
            for v in grupo:
                for ruim in ("e aí", "e ai", "http", "r$", "🙂"):
                    self.assertNotIn(ruim, v.lower())
                self.assertFalse(any(ord(ch) > 0x2000 for ch in v), f"emoji em {v!r}")
        es = fu["esfriado"]
        self.assertEqual((es["horas"], es["ativo"]), (48, True))
        self.assertGreaterEqual(len(es["variantes"]), 3)


class PromptDaIA(unittest.TestCase):
    def test_regras_do_metodo(self):
        p = roteiros.SISTEMA_IA
        for trecho in ("SPIN", "Sim ou Sim", "Pergunta, comentário, pergunta", "a partir de", "Nunca pergunte \"quer comprar",
                       "15 a 20 minutos", "Se não quiser receber, é só avisar", "CHATBOT DO LEAD"):
            self.assertIn(trecho, p)
        self.assertIn('"acao"', p)  # formato JSON de resposta preservado

    def test_nao_manda_mentir_que_e_humano(self):
        p = roteiros.SISTEMA_IA
        self.assertNotIn("Nunca diga que é humano se perguntarem", p)
        self.assertIn("NÃO minta", p)
        self.assertIn("assistente do Nilton", p)
        self.assertIn("o Nilton fala com você pessoalmente", p)

    def test_base_tem_preco_chatbot_e_reuniao(self):
        base = roteiros.BASE_PADRAO
        for trecho in ("a partir de R$ 450", "a partir de R$ 1.200", "só se perguntarem", "CHATBOT", "15 a 20 minutos", "NUNCA: inventar cases"):
            self.assertIn(trecho, base)
        self.assertEqual(app.CONFIG_PADRAO["agente"]["base"], base)


class Migracao(unittest.TestCase):
    ANTIGO = {"campanhas": {"sem_presenca": {"ativo": False, "estrategia": "estratégia antiga", "variantes": ["texto antigo?"]}},
              "followup": {"ativo": True, "dias": [2, 5], "variantes": [["fu antigo"], ["fu antigo 2"]]}}

    def carrega(self, cfg):
        reinicia()
        with open(os.path.join(TMP, "config.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f)
        app.config.clear()
        app.carregar()

    def test_troca_textos_guarda_os_antigos_e_preserva_ligado(self):
        self.carrega(self.ANTIGO)
        c = app.config
        self.assertEqual(c["roteiros_versao"], roteiros.ROTEIROS_VERSAO)
        self.assertEqual(c["campanhas"]["sem_presenca"]["variantes"], roteiros.CAMPANHAS_PADRAO["sem_presenca"]["variantes"])
        self.assertFalse(c["campanhas"]["sem_presenca"]["ativo"])                    # o que você ligou/desligou continua
        self.assertEqual(c["followup"]["dias"], [3, 7])
        self.assertEqual(c["followup"]["esfriado"]["horas"], 48)
        self.assertIn(roteiros.MARCA_BASE, c["agente"]["base"])                      # regras novas na base da IA
        antes = c["roteiros_anteriores"]
        self.assertEqual(antes["campanhas"]["sem_presenca"]["variantes"], ["texto antigo?"])
        self.assertEqual(antes["followup"]["dias"], [2, 5])

    def test_nao_repete_a_migracao_e_respeita_edicao_depois(self):
        self.carrega(self.ANTIGO)
        app.config["campanhas"]["sem_presenca"]["variantes"] = ["meu texto?"]
        app.salvar_config()
        app.config.clear()
        app.carregar()
        self.assertEqual(app.config["campanhas"]["sem_presenca"]["variantes"], ["meu texto?"])


if __name__ == "__main__":
    unittest.main()
