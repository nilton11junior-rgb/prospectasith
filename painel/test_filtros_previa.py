"""Filtro de lote e prévia de site: critérios, motivos de corte, HTML/PNG e API sem envio automático."""
import os
import struct
from unittest.mock import patch

from testes_comum import HttpBase, app, lead, reinicia
from filtros_lote import avaliar_lead, enriquecer_cadastro, extrair_cadastro, filtrar_leads
from previa import gancho_m1, gerar, montar_html, recusar_envio


def _ok(**kw):
    base = dict(id="ok", nome="Marcenaria Taquari", categoria="Marcenaria", cidade="São Paulo",
                nota=5, avaliacoes=83, whatsapp="5511988887777", site="")
    base.update(kw)
    return base


class FiltroLote(HttpBase):
    def setUp(self):
        reinicia()

    def test_lead_completo_passa(self):
        r = avaliar_lead(_ok())
        self.assertTrue(r["passou"])
        self.assertEqual(r["cortes"], [])
        # sem CNPJ: aviso, mas não corta
        self.assertTrue(any("CNPJ" in a or "MEI" in a for a in r["avisos"]))

    def test_corta_nota_avaliacoes_whatsapp_e_site_com_motivo(self):
        casos = [
            (_ok(nota=3.2), "nota 3,2 abaixo de 4"),
            (_ok(avaliacoes=8), "8 avaliações (mínimo 15)"),
            (_ok(whatsapp=""), "sem WhatsApp"),
            (_ok(site="https://taquari.example"), "já tem site"),
        ]
        for lead_d, trecho in casos:
            r = avaliar_lead(lead_d)
            self.assertFalse(r["passou"], trecho)
            self.assertTrue(any(trecho in c for c in r["cortes"]), (trecho, r["cortes"]))

    def test_cidade_e_nicho(self):
        r = avaliar_lead(_ok(cidade="Santos"), {"cidade": "São Paulo"})
        self.assertFalse(r["passou"])
        self.assertTrue(any("Santos" in c and "São Paulo" in c for c in r["cortes"]))
        r = avaliar_lead(_ok(categoria="Funilaria"), {"nicho": "marcenaria"})
        self.assertFalse(r["passou"])
        self.assertTrue(any("nicho" in c for c in r["cortes"]))
        r = avaliar_lead(_ok(), {"cidade": "sao paulo", "nicho": "marcenaria"})
        self.assertTrue(r["passou"])

    def test_mei_e_idade_so_cortam_com_dado(self):
        sem = avaliar_lead(_ok())
        self.assertTrue(sem["passou"])
        novo = avaliar_lead(_ok(cnpj_inicio="2025-01-01"), hoje=__import__("datetime").date(2026, 12, 3))
        self.assertFalse(novo["passou"])
        self.assertTrue(any("CNPJ" in c for c in novo["cortes"]))
        mei = avaliar_lead(_ok(mei=True))
        self.assertFalse(mei["passou"])
        self.assertIn("marcado como MEI", mei["cortes"])
        empresa = avaliar_lead(_ok(mei=False, cnpj_inicio="2016-05-13"),
                               hoje=__import__("datetime").date(2026, 12, 3))
        self.assertTrue(empresa["passou"])
        self.assertFalse(any("MEI" in a or "CNPJ" in a for a in empresa["avisos"]))

    def test_enriquecer_sem_cnpj_so_registra_todo(self):
        l = _ok()
        r = enriquecer_cadastro(l, consultar=lambda c: {"cnpj": c})
        self.assertFalse(r["ok"])
        self.assertIn("TODO", r["todo"])
        self.assertIn("TODO", l["cadastro_pendente"])
        self.assertNotIn("cnpj_inicio", l)

    def test_enriquecer_com_brasilapi_preenche_campos(self):
        l = _ok(cnpj="00.000.000/0001-91")
        dados = {"cnpj": "00000000000191", "data_inicio_atividade": "2016-05-13",
                 "opcao_pelo_mei": False, "razao_social": "TAQUARI MOVEIS"}
        r = enriquecer_cadastro(l, consultar=lambda c: dados)
        self.assertTrue(r["ok"])
        self.assertEqual(l["cnpj_inicio"], "2016-05-13")
        self.assertIs(l["mei"], False)
        self.assertEqual(extrair_cadastro(dados)["mei"], False)

    def test_filtrar_separa_aprovados_e_cortados(self):
        lote = filtrar_leads([_ok(), _ok(id="ruim", nota=2, avaliacoes=3, whatsapp="")])
        self.assertEqual(len(lote["aprovados"]), 1)
        self.assertEqual(lote["cortados"][0]["id"], "ruim")
        self.assertGreaterEqual(len(lote["cortados"][0]["cortes"]), 2)


class PreviaSite(HttpBase):
    def setUp(self):
        reinicia()

    def test_html_traz_nome_nicho_nota_e_cidade(self):
        l = _ok()
        doc = montar_html(l)
        for trecho in ("Marcenaria Taquari", "Marcenaria", "São Paulo", "83 avaliações", "Prévia"):
            self.assertIn(trecho, doc)
        self.assertIn(gancho_m1(l).split("?")[0][:20], gancho_m1(l))
        self.assertIn("indicação", gancho_m1(l))

    def test_gerar_cria_png_e_nao_marca_como_enviada(self):
        l = lead()
        app.leads[l["id"]] = l
        with patch("whatsapp.wa_enviar") as enviar, patch("disparo.wa_enviar", create=True) as enviar2:
            info = gerar(l)
        self.assertFalse(info["enviada"])
        self.assertTrue(os.path.isfile(info["html"]))
        self.assertTrue(os.path.isfile(info["png"]))
        with open(info["png"], "rb") as f:
            cab = f.read(24)
        self.assertTrue(cab.startswith(b"\x89PNG\r\n\x1a\n"))
        largura, altura = struct.unpack(">II", cab[16:24])
        self.assertGreater(largura, 10)
        self.assertGreater(altura, 10)
        self.assertFalse(l["previa"]["enviada"])
        enviar.assert_not_called()
        enviar2.assert_not_called()

    def test_recusa_pedido_de_envio(self):
        self.assertIsNotNone(recusar_envio({"enviar": True}))
        self.assertIsNone(recusar_envio({"ids": ["L1"]}))

    def test_api_filtra_grava_motivo_e_nao_descarta_sozinha(self):
        app.leads["ok"] = lead(id="ok", nota=4.9, avaliacoes=40, site="", whatsapp="5511999990000", cidade="Guarujá")
        app.leads["ruim"] = lead(id="ruim", nota=2.0, avaliacoes=2, site="https://x.example", whatsapp="", cidade="Santos")
        status, dados = self.req("/api/leads/filtrar", token=app.API_TOKEN, metodo="POST",
                                 corpo={"ids": ["ok", "ruim"], "cidade": "Guarujá"})
        self.assertEqual(status, 200)
        self.assertEqual([a["id"] for a in dados["aprovados"]], ["ok"])
        self.assertEqual(dados["cortados"][0]["id"], "ruim")
        self.assertTrue(dados["cortados"][0]["cortes"])
        self.assertEqual(app.leads["ruim"]["status"], "novo")  # filtro não muda status
        self.assertFalse(app.leads["ruim"]["filtro_lote"]["passou"])
        self.assertTrue(app.leads["ok"]["filtro_lote"]["passou"])

    def test_api_previa_gera_e_recusa_envio(self):
        import json, urllib.request
        app.leads["L1"] = lead(id="L1")
        with patch("whatsapp.wa_enviar") as enviar, patch("previa.fotografar_html", return_value=False):
            st, dados = self.req("/api/leads/L1/previa", token=app.API_TOKEN, metodo="POST", corpo={})
            st_bad, err = self.req("/api/leads/L1/previa", token=app.API_TOKEN, metodo="POST",
                                   corpo={"enviar": True})
        self.assertEqual(st, 201)
        self.assertFalse(dados["item"]["enviada"])
        self.assertEqual(st_bad, 400)
        self.assertIn("não é enviada automaticamente", err["erro"])
        enviar.assert_not_called()
        st_get, meta = self.req("/api/leads/L1/previa", token=app.API_TOKEN)
        self.assertEqual(st_get, 200)
        self.assertIn("indicação", meta["item"]["gancho"])
        req = urllib.request.Request(self.base + "/api/leads/L1/previa/arquivo?tipo=png",
                                     headers={"X-Prospecta-Token": app.API_TOKEN})
        with urllib.request.urlopen(req, timeout=10) as resp:
            corpo = resp.read()
            self.assertEqual(resp.status, 200)
            self.assertIn("png", resp.headers.get("Content-Type", ""))
        self.assertTrue(corpo.startswith(b"\x89PNG"))
