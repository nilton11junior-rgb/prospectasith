"""Banco de abordagens no Prospecta: carga do JSON, travas (deve_escalar/requer_condicao nunca saem sozinhos), exemplos para
a IA, chatbot, saudação pelo relógio, janelas de envio, follow-ups D3-5/D7-10/48 h e campos pessoa/observacao."""
import time, unittest
from datetime import datetime
from testes_comum import HttpBase, agente, app, lead, reinicia
import banco_abordagens as banco
import chatbot, roteiros

NUM = "5513988887777"


def todas_as_variantes_padrao():
    out = [v for c in roteiros.CAMPANHAS_PADRAO.values() for v in c["variantes"]]
    out += [v for g in roteiros.FOLLOWUP_PADRAO["variantes"] for v in g]
    return out + roteiros.FOLLOWUP_PADRAO["esfriado"]["variantes"]


class CargaDoBanco(unittest.TestCase):
    def test_carrega_265_entradas_com_ids_unicos(self):
        ids = [e["id"] for e in banco.entradas()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 265)
        for e in banco.entradas():
            for campo in ("id", "situacao", "nicho_oferta", "etapa_funil", "mensagem", "variacoes", "quando_usar", "quando_nao_usar", "origem_pagina"):
                self.assertIn(campo, e, e["id"])

    def test_banco_nao_manda_dizer_que_e_humano(self):
        for i in ("OBJ-07", "HAN-03"):
            t = " ".join(banco.textos(banco.por_id(i))).lower()
            self.assertIn("assistente do nilton", t, i)

    def test_so_o_star_lord_no_whatsapp_sem_trava_sai_sozinho(self):
        liberadas = [e for e in banco.entradas() if banco.automatica(e)]
        self.assertGreater(len(liberadas), 150)
        for e in banco.entradas():
            travada = any(e.get(k) for k in banco.BLOQUEIOS) or e["canal"] != "whatsapp" or e["quem_envia"] != "star-lord"
            self.assertEqual(banco.automatica(e), not travada, e["id"])
        for i in ("SAU-08", "GAN-12", "F48-05", "REV-05", "PRE-30", "HAN-02", "BOT-09", "OBJ-07", "GAN-13", "DMI-01", "EML-01"):
            if banco.por_id(i):
                self.assertFalse(banco.automatica(banco.por_id(i)), i)

    def test_variantes_padrao_nunca_vem_de_entrada_travada(self):
        travados = {banco.norma(t) for e in banco.entradas() if not banco.automatica(e) for t in banco.textos(e)}
        for v in todas_as_variantes_padrao():
            self.assertNotIn(banco.norma(v), travados, v)
            self.assertFalse(banco.bloqueado(v), v)
            self.assertLessEqual(banco.variaveis(v), banco.PREENCHIVEIS, v)

    def test_variantes_automaticas_ignoram_entrada_travada(self):
        self.assertEqual(banco.variantes_automaticas(["SAU-08", "F48-05", "REV-05", "GAN-13"]), [])

    def test_texto_bloqueado_e_reconhecido(self):
        e = banco.por_id("F48-05")
        self.assertTrue(banco.bloqueado(e["mensagem"]))
        self.assertTrue(banco.bloqueado(banco.textos(banco.por_id("SAU-08"))[0]))
        self.assertFalse(banco.bloqueado(banco.textos(banco.por_id("SAU-01"))[0]))


class ExemplosParaIA(unittest.TestCase):
    def setUp(self):
        reinicia()

    def conv(self, *msgs):
        return {"msgs": [{"t": time.time(), "de": de, "txt": t} for de, t in msgs]}

    def ids(self, l, c, seg=None):
        _, itens = banco.exemplos(l, c, app.preenche, seg)
        return [i for i, _, _ in itens]

    def test_primeira_resposta_ao_d0_traz_ganchos_e_o_nicho(self):
        rotulo, itens = banco.exemplos(lead(categoria="Dentista"), self.conv(("auto", "Oi!"), ("lead", "Oi, tudo bem e você?")), app.preenche, "sem_presenca")
        ids = [i for i, _, _ in itens]
        self.assertIn("SAU-05", ids)
        rotulo, itens = banco.exemplos(lead(categoria="Dentista"), self.conv(("auto", "Oi!"), ("lead", "Bom dia")), app.preenche, "sem_presenca")
        ids = [i for i, _, _ in itens]
        self.assertIn("hora do gancho", rotulo)
        self.assertIn("GAN-04", ids)
        self.assertTrue(any(i.startswith("GN-") for i in ids), ids)          # nicho do dentista
        self.assertTrue(3 <= len(ids) <= 5, ids)

    def test_preco_objecao_chatbot_e_reuniao(self):
        l = lead()
        self.assertIn("PRE-00", self.ids(l, self.conv(("auto", "oi"), ("ia", "gancho"), ("lead", "Quanto custa um site?"))))
        self.assertIn("OBJ-02", self.ids(l, self.conv(("auto", "oi"), ("ia", "gancho"), ("lead", "já tenho site, obrigado"))))
        self.assertIn("OBJ-01", self.ids(l, self.conv(("auto", "oi"), ("ia", "x"), ("lead", "vou pensar"))))
        self.assertIn("MAR-01", self.ids(l, self.conv(("auto", "oi"), ("ia", "x"), ("lead", "pode falar sim"))))
        c = self.conv(("auto", "oi"), ("lead", "Digite 1 para vendas"))
        c["parece_bot"] = True
        ids = self.ids(l, c)
        self.assertIn("BOT-01", ids)
        self.assertFalse(any(i.startswith(("GAN", "GN-", "OFE")) for i in ids))   # nada de gancho para o robô

    def test_nunca_exemplo_de_entrada_travada_nem_preco_fora_de_hora(self):
        for texto in ("quanto custa", "já tenho", "é um robô?", "quero fechar", "manda proposta", "oi", "não sou o responsável", "sistema"):
            _, itens = banco.exemplos(lead(), self.conv(("auto", "oi"), ("ia", "x"), ("lead", texto)), app.preenche)
            for i, _, _ in itens:
                self.assertTrue(banco.automatica(banco.por_id(i)), (texto, i))

    def test_prompt_traz_exemplos_dados_do_lead_e_regras(self):
        app.leads["a"] = l = lead(id="a", pessoa="Lucas", observacao="o último post é de agosto")
        c = self.conv(("auto", "Oi"), ("lead", "Quanto custa?"))
        p = agente.prompt_conversa(l, c)
        self.assertIn("EXEMPLOS DO BANCO DE ABORDAGENS", p)
        self.assertIn("[PRE-00", p)
        self.assertIn("Lucas", p)
        self.assertIn("o último post é de agosto", p)
        self.assertIn("BASE SITH.IA v4", p)          # base padrão com preço a partir de, chatbot e reunião
        self.assertIn("parece pessoa", p)
        c["parece_bot"] = True
        self.assertIn("PARECE CHATBOT", agente.prompt_conversa(l, c))

    def test_observacao_nao_vira_dado_inventado_nos_exemplos(self):
        _, itens = banco.exemplos(lead(), self.conv(("auto", "Oi"), ("lead", "Bom dia")), app.preenche)
        textos = " ".join(t for _, _, t in itens)
        self.assertIn("{observacao}", textos)       # sem dado, fica literal para a IA saber que falta (nunca inventa)


class Chatbot(unittest.TestCase):
    def setUp(self):
        reinicia()
        app.leads["a"] = lead(id="a", status="contatado")

    def test_sinais_de_robo(self):
        for t in ("Olá! Digite 1 para vendas e 2 para suporte", "Escolha uma opção:\n1 - Agendar\n2 - Atendente", "Este é um atendimento automático",
                  "Sou a Bia, assistente virtual da clínica", "Nosso horário de atendimento é de seg a sex", "Bem-vindo à Clínica Sorriso!"):
            self.assertTrue(chatbot.parece_chatbot(t), t)
        for t in ("Oi, tudo bem e você?", "Pode falar", "Sou o dono", "não tenho interesse", "Estamos fechados hoje"):
            self.assertFalse(chatbot.parece_chatbot(t), t)

    def test_resposta_instantanea_com_texto_pronto_e_repeticao(self):
        longo = "Olá, seja muito bem recebido na nossa clínica, em instantes alguém da equipe vai responder a sua mensagem com todo o cuidado."
        self.assertTrue(chatbot.parece_chatbot(longo, segundos=2))
        self.assertFalse(chatbot.parece_chatbot(longo, segundos=40))
        self.assertFalse(chatbot.parece_chatbot("Pode falar", segundos=2))
        self.assertTrue(chatbot.parece_chatbot("Obrigado pela mensagem, retornamos em breve", anterior="Obrigado pela mensagem, retornamos em breve"))

    def ev(self, texto, mid):
        app.wa_evento({"event": "message.any", "payload": {"id": mid, "from": NUM + "@c.us", "to": "551300000000@c.us",
                                                         "fromMe": False, "body": texto, "timestamp": time.time()}})

    def test_evento_marca_lead_e_nao_confunde_menu_com_pedido_de_parar(self):
        app.conversas[NUM] = {"numero": NUM, "lead_id": "a", "ia": True, "msgs": [{"t": time.time() - 60, "de": "auto", "txt": "Oi"}]}
        self.ev("Olá! Digite 1 para vendas ou 0 para sair", "b1")
        l, c = app.leads["a"], app.conversas[NUM]
        self.assertTrue(l["tem_chatbot"])
        self.assertTrue(c["parece_bot"])
        self.assertFalse(l.get("optout"))                      # "sair" do menu não é pedido de parar
        self.assertNotEqual(l["status"], "descartado")
        self.ev("Oi, aqui é a Ana, pode falar", "b2")          # entrou uma pessoa
        self.assertFalse(app.conversas[NUM]["parece_bot"])
        self.assertTrue(app.leads["a"]["tem_chatbot"])         # o registro no lead continua (playbook: tem_chatbot = sim)

    def test_ia_para_depois_de_2_tentativas_com_robo(self):
        c = app.conversas[NUM] = {"numero": NUM, "lead_id": "a", "ia": True, "parece_bot": True, "bot_msgs": 3,
                                  "msgs": [{"t": 1, "de": "lead", "txt": "Digite 1"}]}
        original, agente.ia_decide = agente.ia_decide, lambda *a: self.fail("não devia chamar a IA")
        try:
            agente.ia_responder(NUM)
        finally:
            agente.ia_decide = original
        self.assertFalse(c["ia"])
        self.assertIn("Chatbot sem humano", c["ia_motivo"])


class SaudacaoEJanelas(unittest.TestCase):
    def hora(self, h, m=0, dia=7):  # 7/12/2026 é segunda-feira
        return datetime(2026, 12, dia, h, m, tzinfo=app.BR)

    def test_saudacao_pelo_relogio(self):
        casos = {8: "Bom dia", 11: "Bom dia", 12: "Boa tarde", 15: "Boa tarde", 17: "Boa tarde", 18: "Boa noite", 22: "Boa noite"}
        for h, esperado in casos.items():
            self.assertEqual(app.saudacao(self.hora(h)), esperado, h)

    def test_boa_noite_nunca_dentro_da_janela_de_envio(self):
        ae = {"dias": [0, 1, 2, 3, 4], "hora_ini": "09:00", "hora_fim": "23:00"}   # mesmo com janela larga configurada
        for h in range(24):
            for m in (0, 30, 59):
                if app.na_janela(ae, self.hora(h, m)):
                    self.assertNotEqual(app.saudacao(self.hora(h, m)), "Boa noite", (h, m))

    def test_janela_do_playbook_sem_almoco_noite_nem_fim_de_semana(self):
        ae = {"dias": [0, 1, 2, 3, 4], "hora_ini": "09:00", "hora_fim": "18:00"}
        self.assertTrue(app.na_janela(ae, self.hora(9, 0)))
        self.assertTrue(app.na_janela(ae, self.hora(11, 59)))
        self.assertFalse(app.na_janela(ae, self.hora(12, 30)))
        self.assertTrue(app.na_janela(ae, self.hora(14, 0)))
        self.assertFalse(app.na_janela(ae, self.hora(18, 0)))
        self.assertFalse(app.na_janela(ae, self.hora(10, 0, dia=12)))   # sábado
        self.assertFalse(app.na_janela(ae, self.hora(10, 0, dia=13)))   # domingo


class Cadencia(unittest.TestCase):
    def setUp(self):
        reinicia()
        app.leads["a"] = lead(id="a", status="contatado")
        self.c = app.conversas[NUM] = {"numero": NUM, "lead_id": "a", "followups": 0, "ia": True,
                                       "msgs": [{"t": time.time(), "de": "auto", "txt": "oi"}]}

    def volta(self, dias):
        for m in self.c["msgs"]:
            m["t"] -= dias * 86400

    def test_d3_a_d5_depois_encerramento_d7_a_d10(self):
        self.volta(2.9)
        self.assertIsNone(app.proximo_followup())             # antes de D3 nada
        self.volta(2.2)                                       # 5,1 dias: já passou de D5 para qualquer conversa
        self.assertEqual(app.proximo_followup()[2], 0)
        self.c["followups"] = 1
        self.c["msgs"].append({"t": time.time() - 2.5 * 86400, "de": "followup", "txt": "fu1"})
        self.assertIsNone(app.proximo_followup())             # 5,1 dias ainda é cedo para o encerramento
        self.volta(5)                                         # 10,1 dias
        self.assertEqual(app.proximo_followup()[2], 1)
        self.c["followups"] = 2
        self.assertIsNone(app.proximo_followup())             # só dois toques, depois ponto final

    def test_dia_do_toque_e_estavel_para_a_mesma_conversa(self):
        self.volta(4)
        self.assertEqual(bool(app.proximo_followup()), bool(app.proximo_followup()))

    def test_nunca_menos_de_2_dias_depois_da_ultima_mensagem(self):
        self.volta(8)
        self.c["followups"] = 1
        self.c["msgs"].append({"t": time.time() - 3600, "de": "followup", "txt": "recente"})
        self.assertIsNone(app.proximo_followup())

    def esfria(self, horas, ultima="ia"):
        self.c["followups"] = 0
        self.c["msgs"] = [{"t": time.time() - 100 * 3600, "de": "auto", "txt": "oi"}, {"t": time.time() - 99 * 3600, "de": "lead", "txt": "oi, tudo bem"},
                          {"t": time.time() - horas * 3600, "de": ultima, "txt": "gancho"}]
        app.leads["a"]["status"] = "respondeu"

    def test_48h_so_em_fio_que_respondeu_e_esfriou(self):
        self.esfria(47)
        self.assertIsNone(app.proximo_esfriado())
        self.esfria(49)
        self.assertEqual(app.proximo_esfriado()[1]["id"], "a")
        self.esfria(130)                                       # velho demais: fica para o Nilton
        self.assertIsNone(app.proximo_esfriado())

    def test_48h_respeita_travas(self):
        for mexe in (lambda: self.c.update(f48=1), lambda: self.c.update(ia=False), lambda: self.c.update(parece_bot=True),
                     lambda: app.leads["a"].update(optout=True), lambda: app.leads["a"].update(reuniao={"inicio": "x"}),
                     lambda: app.leads["a"].update(status="descartado"), lambda: app.leads["a"].update(status="reuniao")):
            self.esfria(60)
            mexe()
            self.assertIsNone(app.proximo_esfriado())
            self.c.pop("f48", None); self.c["ia"] = True; self.c.pop("parece_bot", None)
            for k in ("optout", "reuniao"):
                app.leads["a"].pop(k, None)
        self.esfria(60, ultima="eu")                          # o Nilton respondeu por último: não é com a automação
        self.assertIsNone(app.proximo_esfriado())

    def test_48h_nunca_sem_resposta_previa_do_lead(self):
        self.esfria(60)
        self.c["msgs"] = [m for m in self.c["msgs"] if m["de"] != "lead"]
        self.assertIsNone(app.proximo_esfriado())

    def test_texto_automatico_troca_variacao_e_recusa_o_que_nao_pode(self):
        l = lead(pessoa="Ana")
        t = app.texto_automatico(["Oi, {pessoa}, volto na {dia_semana}."], "t1", l, {"dia_semana": "terça"})
        self.assertEqual(t, "Oi, Ana, volto na terça.")
        # sem 2 horários livres na agenda o texto com {horario1} é descartado e vale a outra variação
        app.config["agenda"].update(dias=[], inicio="09:00", fim="09:30")
        t = app.texto_automatico(["Tenho {horario1} ou {horario2}.", "Sem horário aqui."], "t2", l)
        self.assertEqual(t, "Sem horário aqui.")
        with self.assertRaises(ValueError):
            app.texto_automatico(["Tenho {horario1} ou {horario2}."], "t3", l)
        with self.assertRaises(ValueError):                    # texto de entrada travada do banco nunca sai
            app.texto_automatico([banco.por_id("F48-05")["mensagem"]], "t4", l)
        with self.assertRaises(ValueError):
            app.texto_automatico([banco.textos(banco.por_id("SAU-08"))[0]], "t5", l)

    def test_texto_com_horario_usa_agenda_real(self):
        app.config["agenda"].update(dias=list(range(7)), inicio="09:00", fim="12:00", duracao=30, antecedencia_h=0)
        t = app.texto_automatico(["Tenho {horario1} ou {horario2}."], "t6", lead())
        self.assertNotIn("{", t)
        self.assertEqual(t.count("/"), 2)                      # "ter 08/12 09:30"


class PlaceholdersEFiltros(HttpBase):
    def test_pessoa_observacao_e_horarios_com_fallback_seguro(self):
        l = lead(pessoa="", observacao="")
        self.assertEqual(app.preenche("Oi, {pessoa}!", l), "Oi, pessoal da Clínica Sorriso!")
        self.assertIn("dá para melhorar a presença online da Clínica Sorriso", app.preenche("reparei que {observacao}", l))
        self.assertEqual(app.preenche("reparei que {observacao}.", lead(observacao="  o site demora para abrir. ")), "reparei que o site demora para abrir.")
        self.assertIn("{observacao}", app.preenche("{observacao}", l, fallback=False))
        self.assertEqual(app.preenche("Tenho {horario1} ou {horario2}", l, {"horario1": "ter 09:00", "horario2": "qua 10:00"}), "Tenho ter 09:00 ou qua 10:00")

    def test_variaveis_sobrando(self):
        self.assertEqual(app.variaveis_sobrando("Oi {x} e {y}"), ["{x}", "{y}"])
        self.assertEqual(app.variaveis_sobrando("Oi"), [])

    def test_api_grava_pessoa_e_observacao(self):
        reinicia()
        app.leads["a"] = lead(id="a")
        tok = app.API_TOKEN
        status, l = self.req("/api/leads/a", token=tok, metodo="PATCH", corpo={"pessoa": "  Lucas   Martins ", "observacao": "x" * 500})
        self.assertEqual(status, 200)
        self.assertEqual(l["pessoa"], "Lucas Martins")
        self.assertEqual(len(l["observacao"]), 300)
        self.assertIn("Lucas", app.preenche("Oi, {pessoa}", app.leads["a"]))


class MigracaoDaBase(unittest.TestCase):
    def carrega(self, base):
        import json, os
        from testes_comum import TMP
        reinicia()
        with open(os.path.join(TMP, "config.json"), "w", encoding="utf-8") as f:
            json.dump({"roteiros_versao": 3, "agente": {"base": base}, "campanhas": {}, "followup": {"ativo": False, "dias": [1, 3, 6], "variantes": [["x"]]}}, f)
        app.config.clear()
        app.carregar()

    def test_base_vazia_recebe_a_padrao(self):
        self.carrega("")
        self.assertEqual(app.config["agente"]["base"].strip(), roteiros.BASE_PADRAO.strip())
        self.assertFalse(app.config["followup"]["ativo"])         # o que o Nilton desligou continua desligado

    def test_base_do_nilton_e_guardada_e_recebe_as_regras_novas(self):
        self.carrega("A SITH.IA faz sites. Nunca fale de preço.")
        base = app.config["agente"]["base"]
        self.assertTrue(base.startswith("A SITH.IA faz sites."))
        self.assertIn(roteiros.MARCA_BASE, base)
        self.assertEqual(app.config["roteiros_anteriores"]["agente_base"], "A SITH.IA faz sites. Nunca fale de preço.")
        self.assertEqual(app.config["followup"]["dias"], [3, 7])
        self.assertEqual(app.config["roteiros_anteriores"]["followup"]["dias"], [1, 3, 6])

    def test_nao_duplica_a_base_se_ja_tem_a_marca(self):
        self.carrega(roteiros.BASE_PADRAO)
        self.assertEqual(app.config["agente"]["base"].count(roteiros.MARCA_BASE), 1)


if __name__ == "__main__":
    unittest.main()
