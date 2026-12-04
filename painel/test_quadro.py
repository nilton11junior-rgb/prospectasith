"""Quadro comercial e carga de dados já gravados, sem migração de leads."""
import json, os, unittest

import rotas_atendimento
from testes_comum import HttpBase, app, lead, reinicia


NOTA = "recusou: já tem equipe de vídeo"


def lead_self():
    return lead(id="selfstudio", nome="Self Studio", categoria="Estúdio de vídeo", status="descartado",
                observacao=NOTA, obs=NOTA, historico=[
                    {"t": 1, "tipo": "whatsapp", "txt": "Oi, pessoal! Bom dia, aqui é o Nilton, da SITH.IA."},
                    {"t": 2, "tipo": "whatsapp", "txt": "Passando para falar de reels."},
                    {"t": 3, "tipo": "nota", "txt": NOTA},
                ])


class CargaAntiga(unittest.TestCase):
    def test_config_e_historico_antigos_abrem_sem_gravar(self):
        reinicia()
        with open(app.ARQ_LEADS, "w", encoding="utf-8") as f:
            json.dump({"selfstudio": lead_self()}, f)
        antigo = {"roteiros_versao": app.ROTEIROS_VERSAO, "padrao": "apresentacao",
                  "templates": app.CONFIG_PADRAO["templates"]}
        with open(app.ARQ_CONFIG, "w", encoding="utf-8") as f:
            json.dump(antigo, f)
        with open(app.ARQ_CONFIG, encoding="utf-8") as f:
            antes = f.read()
        app.leads.clear()
        app.config.clear()
        app.carregar()
        item = app.leads["selfstudio"]
        self.assertEqual([e["tipo"] for e in item["historico"]], ["whatsapp", "whatsapp", "nota"])
        self.assertEqual(item["historico"][2]["txt"], NOTA)
        self.assertEqual(item["obs"], NOTA)
        self.assertIn("Reel IA", app.config["material_video"]["pitch"])
        self.assertNotIn("material_video", json.loads(antes))
        with open(app.ARQ_CONFIG, encoding="utf-8") as f:
            self.assertEqual(f.read(), antes)
        reinicia()


class QuadroHttp(HttpBase):
    def test_ficha_mostra_historico_e_material_nao_mexe_no_lead(self):
        reinicia()
        app.leads["selfstudio"] = lead_self()
        app.salvar_leads()
        st, ficha = self.req("/api/leads/selfstudio", token=app.API_TOKEN)
        self.assertEqual(st, 200)
        self.assertEqual([e["txt"] for e in ficha["historico"]], [
            "Oi, pessoal! Bom dia, aqui é o Nilton, da SITH.IA.",
            "Passando para falar de reels.",
            NOTA,
        ])
        st, lista = self.req("/api/leads", token=app.API_TOKEN)
        self.assertEqual(st, 200)
        card = next(x for x in lista if x["id"] == "selfstudio")
        self.assertEqual(card["ultima_nota"], NOTA)
        self.assertNotIn("historico", card)
        st, material = self.req("/api/material-video", token=app.API_TOKEN, metodo="POST", corpo={
            "pitch": "Mostrar o reel na chamada.", "notas": "Sem desconto.",
            "links": [{"nome": "Reel", "url": "https://exemplo.test/reel"}, {"nome": "", "url": ""}],
        })
        self.assertEqual(st, 200)
        self.assertEqual(material["pitch"], "Mostrar o reel na chamada.")
        self.assertEqual(material["links"], [{"nome": "Reel", "url": "https://exemplo.test/reel"}])
        self.assertEqual(app.leads["selfstudio"]["historico"][2]["txt"], NOTA)
        st, negado = self.req("/api/wa/enviar", token=app.API_TOKEN, metodo="POST",
                              corpo={"numero": "5511999999999", "texto": "oi"})
        self.assertEqual(st, 400)
        self.assertIn("erro", negado)


class PareamentoWa(HttpBase):
    def test_status_nao_inicia_sessao_e_conectar_sim(self):
        chamadas = []
        orig_g, orig_s = rotas_atendimento.waha_garante_sessao, rotas_atendimento.wa_status

        def garante():
            chamadas.append("conectar")
            raise RuntimeError("parei")

        rotas_atendimento.waha_garante_sessao = garante
        rotas_atendimento.wa_status = lambda: {"servico": False, "conexao": "desligado", "qr": None}
        try:
            st, body = self.req("/api/wa/status", token=app.API_TOKEN)
            self.assertEqual((st, body["conexao"], chamadas), (200, "desligado", []))
            self.assertNotIn("msgs", body)
            st, _ = self.req("/api/wa/conectar", token=app.API_TOKEN, metodo="POST", corpo={})
            self.assertEqual(chamadas, ["conectar"])
            self.assertEqual(st, 502)
        finally:
            rotas_atendimento.waha_garante_sessao = orig_g
            rotas_atendimento.wa_status = orig_s

    def test_ajustes_so_conecta_no_clique_e_sem_fio(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(raiz, "painel", "static", "js", "ajustes.js"), encoding="utf-8") as f:
            js = f.read()
        with open(os.path.join(raiz, "painel", "static", "js", "whatsapp.js"), encoding="utf-8") as f:
            wa = f.read()
        vista = js.split("VIEWS.config", 1)[1].split("function paraConsultaWa", 1)[0]
        self.assertIn("Conectar WhatsApp", js)
        self.assertIn('id="waCon"', js)
        self.assertIn("con.onclick = pedirConexaoWa", js)
        self.assertNotIn("pedirConexaoWa()", js.replace("async function pedirConexaoWa()", "", 1))
        self.assertNotIn("/api/wa/conectar", vista)
        self.assertNotIn("/api/wa/status", vista)
        self.assertNotIn("/api/conversas", js)
        self.assertNotIn("cv-list", js)
        self.assertNotIn("chat-b", js)
        self.assertIn('location.replace("#/funil")', wa)
        self.assertNotIn("cv-list", wa)
        self.assertNotIn("/api/wa/conectar", wa)
