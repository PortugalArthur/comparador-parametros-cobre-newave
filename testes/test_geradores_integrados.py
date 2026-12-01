"""Fluxo das saídas pequenas dos dois modelos até o HTML, sem o avaliador."""

from contextlib import redirect_stdout
import hashlib
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

import pyarrow as pa
import pyarrow.parquet as pq

from comparador.executar import gerar
from geradores.consolidar_vazoes_incrementais_e_lags import consolidar
from geradores.converter_qincr_newave import converter_qincr
from geradores.parametros_par_newave import ler_parametros_parpvaz
from testes.fixtures_parpvaz import escrever_parpvaz


class GeradoresIntegradosTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name)
        self.deck = self.raiz / "deck com espacos"
        (self.deck / "system").mkdir(parents=True)
        self.stochastic = self.raiz / "output" / "stochastic"
        self.stochastic.mkdir(parents=True)
        self.hydros = self.raiz / "output" / "simulation" / "hydros"
        self.qincr = self.raiz / "QINCR"
        self.qincr.mkdir()
        self.parpvaz = self.raiz / "parpvaz.dat"
        escrever_parpvaz(self.parpvaz)
        self.usinas = [(7, 101, "SAO JOSE"), (8, 305, "ITIQUIRA II")]
        self.etapas = [(30, "2027-11-01", "2027-12-01", 10),
                       (4, "2027-12-01", "2028-01-01", 11),
                       (99, "2028-01-01", "2028-02-01", 0),
                       (17, "2028-02-01", "2028-03-01", 1)]
        self.salvar(self.deck / "config.json", {"estimation": {"max_order": 6}})
        self.salvar(self.deck / "system/hydros.json", {"hydros": [{"id": h, "name": n} for h, _, n in self.usinas]})
        self.salvar(self.deck / "stages.json", {
            "season_definitions": {"cycle_type": "monthly", "seasons": [{"id": m-1, "month_start": m} for m in range(1, 13)]},
            "stages": [{"id": sid, "start_date": ini, "end_date": fim, "season_id": mes} for sid, ini, fim, mes in self.etapas]})
        relatorio = ler_parametros_parpvaz(self.parpvaz, 6)
        ar, anual, sazonal, ajustes = [], [], [], {"hydros": {}}
        for hid, codigo, nome in self.usinas:
            listas = [[] for _ in range(12)]
            for sid, _, _, mes in self.etapas:
                p = relatorio.parametros[codigo, mes+1]
                listas[mes] = [p[f"ar_coefficient_lag_{k}"] for k in range(1, p["ar_order"]+1)]
                ar.extend(dict(hydro_id=hid, stage_id=sid, lag=k, coefficient=v) for k, v in enumerate(listas[mes], 1))
                anual.append(dict(hydro_id=hid, stage_id=sid, **{k: p[k] for k in ["annual_coefficient", "annual_mean_m3s", "annual_std_m3s"]}))
                sazonal.append(dict(hydro_id=hid, stage_id=sid, mean_m3s=p["seasonal_mean_m3s"], std_m3s=p["seasonal_std_m3s"]))
            ajustes["hydros"][str(hid)] = {"selected_order": 6, "coefficients": listas}
            linhas = ["ESTUDO", f"VAZAO INCREMENTAL DA USINA (m3/s) USINA:{nome}"]
            for ano, meses in [(2027, [11, 12]), (2028, [1, 2])]:
                linhas += [f"ANO: {ano}", " ".join(map(str, meses)) + " MEDIA"]
                linhas += [f"{c} {10+c:.2f} {20+c:.2f} 9999.00" for c in [2, 1]]
                linhas += [r + " " + " ".join(["0.00"] * (3 if r == "MEDIA" else 2)) for r in ["MEDIA", "DPADRAO", "MIN", "P5", "P95", "MAX"]]
            (self.qincr / f"qincruh{codigo}.out").write_text("\n".join(linhas), encoding="utf-8")
        for nome, linhas in [("inflow_ar_coefficients", ar), ("inflow_annual_component", anual), ("inflow_seasonal_stats", sazonal)]:
            pq.write_table(pa.Table.from_pylist(linhas), self.stochastic / (nome + ".parquet"))
        self.salvar(self.stochastic / "fitting_report.json", ajustes)
        for c in [0, 1]:
            destino = self.hydros / f"scenario_id={c}"
            destino.mkdir(parents=True)
            linhas = [dict(scenario_id=c, stage_id=sid, node_id=0, hydro_id=hid,
                           block_id=b, incremental_inflow_m3s=float(100+c+hid) if b is None else 999.,
                           inflow_nonnegativity_slack_m3s=.25 if b == 0 else 99.)
                      for hid, _, _ in self.usinas for sid, _, _, _ in self.etapas for b in [None, 0, 1]]
            pq.write_table(pa.Table.from_pylist(linhas), destino / "data.parquet")

    @staticmethod
    def salvar(caminho, valor):
        caminho.write_text(json.dumps(valor), encoding="utf-8")

    def test_saidas_dos_dois_geradores_alimentam_comparador_sem_alterar_fontes(self):
        origens = {p: hashlib.sha256(p.read_bytes()).digest() for p in self.raiz.rglob("*") if p.is_file()}
        with redirect_stdout(StringIO()):
            novo = consolidar(self.hydros, self.raiz / "novo.parquet", pasta_deck=self.deck, pasta_stochastic=self.stochastic)
            nw = converter_qincr(self.qincr, self.deck, self.raiz / "newave.parquet", arquivo_parpvaz=self.parpvaz)
            html, resultado = gerar(novo, nw, self.deck, self.raiz / "comparacao.html", progresso=lambda _: None)
        self.assertTrue(html.is_file())
        self.assertEqual(len(resultado["linhas"]), 8)
        self.assertEqual(resultado["totais"]["fora"], 0)
        self.assertEqual(resultado["totais"]["sc"], 0)
        for caminho in [novo, nw]:
            self.assertEqual(pq.read_metadata(caminho).num_rows, 16)
            linhas = pq.read_table(caminho).to_pylist()
            dezembro = next(r for r in linhas if r["stage_id"] == 4)
            novembro = next(r for r in linhas if r["stage_id"] == 30)
            self.assertEqual(dezembro["ar_order"], 2)
            self.assertEqual(dezembro["ar_coefficient_lag_1"], 0.)
            self.assertIsNone(dezembro["ar_coefficient_lag_3"])
            self.assertEqual(novembro["ar_order"], 0)
        for p, soma in origens.items():
            self.assertEqual(hashlib.sha256(p.read_bytes()).digest(), soma, str(p))

    def test_falha_de_consistencia_preserva_parquet_existente(self):
        saida = self.raiz / "existente.parquet"
        saida.write_bytes(b"resultado anterior")
        rel = json.loads((self.stochastic / "fitting_report.json").read_text())
        rel["hydros"]["7"]["coefficients"][0] = [.999]
        self.salvar(self.stochastic / "fitting_report.json", rel)
        with redirect_stdout(StringIO()), self.assertRaisesRegex(ValueError, "difere do Parquet"):
            consolidar(self.hydros, saida, pasta_deck=self.deck, pasta_stochastic=self.stochastic)
        self.assertEqual(saida.read_bytes(), b"resultado anterior")


if __name__ == "__main__":
    unittest.main()
