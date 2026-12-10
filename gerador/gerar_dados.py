"""Gerador da base hospitalar fictícia.

Gera arquivos CSV prontos para COPY no PostgreSQL. Todos os dados são
sintéticos e reproduzíveis a partir de uma semente (--seed).

Uso:
    python gerador/gerar_dados.py --pacientes 50000 --saida dados
"""

from __future__ import annotations

import argparse
import hashlib
import heapq
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd

import referencias as ref

TS_FMT = "%Y-%m-%d %H:%M:%S"
MIN = np.timedelta64(1, "m")


# ----------------------------------------------------------------------
# Utilitários
# ----------------------------------------------------------------------

def lognormal(rng, media, sigma, n):
    """Lognormal parametrizada pela média desejada."""
    mu = math.log(media) - sigma ** 2 / 2
    return rng.lognormal(mu, sigma, n)


def escolher(rng, opcoes, pesos, n):
    p = np.asarray(pesos, dtype=float)
    return rng.choice(np.asarray(opcoes, dtype=object), size=n, p=p / p.sum())


def salvar(df: pd.DataFrame, pasta: Path, nome: str):
    caminho = pasta / f"{nome}.csv"
    df.to_csv(caminho, index=False, date_format=TS_FMT)
    print(f"  {nome:<22} {len(df):>10,} linhas")


# ----------------------------------------------------------------------
# Calendário: distribui atendimentos no tempo com tendência e sazonalidade
# ----------------------------------------------------------------------

PESO_DIA_SEMANA = {  # seg..dom
    "A": [1.00, 1.00, 1.00, 1.00, 0.95, 0.25, 0.03],
    "E": [1.00, 1.00, 1.00, 1.00, 0.95, 0.45, 0.05],
    "U": [1.12, 1.02, 1.00, 0.98, 1.00, 0.92, 0.95],
    "I": [1.05, 1.05, 1.00, 1.00, 1.00, 0.70, 0.65],
}
# Inverno (mai-jul) aumenta urgência respiratória
PESO_MES = {
    "A": [0.85, 0.95, 1.05, 1.0, 1.05, 1.0, 0.95, 1.05, 1.05, 1.05, 1.0, 0.8],
    "E": [0.85, 0.95, 1.05, 1.0, 1.05, 1.0, 0.95, 1.05, 1.05, 1.05, 1.0, 0.8],
    "U": [0.90, 0.90, 0.95, 1.0, 1.15, 1.25, 1.20, 1.05, 0.95, 0.90, 0.90, 0.95],
    "I": [0.92, 0.95, 1.0, 1.0, 1.08, 1.12, 1.10, 1.02, 0.98, 0.97, 0.95, 0.92],
}
PESO_HORA = {
    "A": [0] * 7 + [6, 9, 9, 8, 5, 3, 7, 8, 8, 6, 3] + [0] * 6,
    "E": [0] * 6 + [4, 9, 9, 8, 7, 5, 3, 5, 6, 6, 5, 3, 1] + [0] * 5,
    "U": [2, 1.5, 1, 1, 1, 1.5, 2.5, 4, 6, 7, 7.5, 7, 6, 6, 6.5, 6.5, 6.5, 7, 7.5, 8, 7, 5.5, 4, 3],
    "I": [1, 1, 1, 1, 1, 1, 2, 5, 7, 7, 6, 5, 4, 4, 4, 4, 3, 3, 3, 2.5, 2, 1.5, 1, 1],
}


def sortear_datas(rng, tipo, n, inicio, fim, crescimento_ano=0.06):
    dias = pd.date_range(inicio, fim, freq="D")
    anos = np.asarray((dias - dias[0]).days) / 365.25
    peso = (1 + crescimento_ano) ** anos
    peso = peso * np.array(PESO_DIA_SEMANA[tipo])[dias.dayofweek]
    peso = peso * np.array(PESO_MES[tipo])[dias.month - 1]
    peso = peso / peso.sum()
    dia = rng.choice(dias.values, size=n, p=peso)
    ph = np.array(PESO_HORA[tipo], dtype=float)
    hora = rng.choice(24, size=n, p=ph / ph.sum())
    minuto = rng.integers(0, 60, n)
    return dia + hora * np.timedelta64(60, "m") + minuto * MIN


# ----------------------------------------------------------------------
# Gerador
# ----------------------------------------------------------------------

class Gerador:
    def __init__(self, args):
        self.a = args
        self.rng = np.random.default_rng(args.seed)
        self.inicio = pd.Timestamp(args.inicio)
        self.fim = pd.Timestamp(args.fim) + pd.Timedelta(hours=23, minutes=59)
        self.corte = np.datetime64(self.fim)
        self.saida = Path(args.saida)
        self.saida.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ referências
    def referencias(self):
        r = self.rng
        self.cidade = pd.DataFrame(ref.CIDADES, columns=["cidade_id", "nome", "uf", "peso"])
        self.estab = pd.DataFrame(ref.ESTABELECIMENTOS, columns=["estabelecimento_id", "nome", "cidade_id"])
        self.convenio = pd.DataFrame(ref.CONVENIOS, columns=["convenio_id", "nome", "tipo", "fator_preco", "part"])
        self.plano = pd.DataFrame(ref.PLANOS, columns=["plano_id", "convenio_id", "nome"])
        self.esp = pd.DataFrame(ref.ESPECIALIDADES, columns=["especialidade_id", "nome", "qtd"])
        self.cid = pd.DataFrame(ref.CIDS, columns=["cid_codigo", "descricao", "capitulo"])
        self.proc = pd.DataFrame(ref.PROCEDIMENTOS, columns=["procedimento_codigo", "descricao", "grupo", "valor_referencia"])

        # Prestadores: quantidade proporcional ao porte
        escala = max(self.a.pacientes / 50_000, 0.2)
        linhas, pid = [], 1
        for esp_id, _, qtd in ref.ESPECIALIDADES:
            for _ in range(max(1, round(qtd * escala))):
                sexo = r.random() < 0.5
                primeiro = r.choice(ref.NOMES_F if sexo else ref.NOMES_M)
                sobren = " ".join(r.choice(ref.SOBRENOMES, 2, replace=False))
                titulo = "Dra." if sexo else "Dr."
                linhas.append((pid, f"{titulo} {primeiro} {sobren}", f"FIC-{pid:06d}", esp_id,
                               bool(r.random() > 0.08)))
                pid += 1
        self.prestador = pd.DataFrame(linhas, columns=["prestador_id", "nome", "registro_conselho",
                                                       "especialidade_id", "ativo"])
        self.prest_por_esp = {e: g["prestador_id"].to_numpy()
                              for e, g in self.prestador[self.prestador.ativo].groupby("especialidade_id")}

    # ------------------------------------------------------------ pacientes
    def pacientes_base(self):
        r, n = self.rng, self.a.pacientes
        sexo = np.where(r.random(n) < 0.55, "F", "M")
        # idade na primeira visita: mistura de crianças, adultos e idosos
        faixa = r.choice(4, n, p=[0.04, 0.14, 0.55, 0.27])
        idade = np.select(
            [faixa == 0, faixa == 1, faixa == 2],
            [r.uniform(0, 1, n), r.uniform(1, 14, n), r.uniform(14, 60, n)],
            r.uniform(60, 95, n),
        )
        # "frequência" de cada paciente: poucos pacientes concentram muitos atendimentos
        freq = r.lognormal(0, 1.1, n)
        self.pac = pd.DataFrame({
            "paciente_id": np.arange(1, n + 1),
            "sexo": sexo,
            "idade": idade,
            "freq": freq,
            "convenio_id": r.choice(self.convenio.convenio_id, n, p=self.convenio.part / self.convenio.part.sum()),
            "cidade_id": r.choice(self.cidade.cidade_id, n, p=self.cidade.peso / self.cidade.peso.sum()),
        })

    def _sortear_pacientes(self, n, fator_idade=None, filtro=None):
        w = self.pac["freq"].to_numpy().copy()
        if fator_idade is not None:
            w *= fator_idade(self.pac["idade"].to_numpy())
        if filtro is not None:
            w *= filtro(self.pac).astype(float)
        return self.rng.choice(len(w), size=n, p=w / w.sum())

    # ------------------------------------------------------------ atendimentos
    def atendimentos(self):
        r = self.rng
        total = int(self.a.pacientes * self.a.atend_por_paciente)
        n_i = int(total * 0.08)
        n_u = int(total * 0.30)
        n_e = int(total * 0.12)
        n_a = total - n_i - n_u - n_e
        idade = self.pac["idade"].to_numpy()
        sexo = self.pac["sexo"].to_numpy()

        blocos = []

        # --- Ambulatorial ---
        idx = self._sortear_pacientes(n_a)
        blocos.append(self._bloco("A", idx, sortear_datas(r, "A", n_a, self.inicio, self.fim)))

        # --- Externo (exames) ---
        idx = self._sortear_pacientes(n_e, lambda a: 0.5 + a / 60)
        blocos.append(self._bloco("E", idx, sortear_datas(r, "E", n_e, self.inicio, self.fim)))

        # --- Internação ---
        idx = self._sortear_pacientes(n_i, lambda a: np.where(a < 1, 3.0, np.where(a > 60, 2.5, 1.0)))
        dh_i = sortear_datas(r, "I", n_i, self.inicio, self.fim)
        bi = self._bloco("I", idx, dh_i)
        # 40% das internações vêm do próprio pronto-socorro
        via_ps = r.random(n_i) < 0.40
        bi["origem_id"] = np.where(via_ps, 5, r.choice([6, 4, 3], n_i, p=[0.75, 0.15, 0.10]))
        bi["carater_id"] = np.where(via_ps | (bi["origem_id"] != 6), 2, 1)
        blocos.append(bi)

        # --- Urgência: avulsas + as que geraram internação ---
        n_pai = int(via_ps.sum())
        n_u_av = max(n_u - n_pai, 0)
        idx = self._sortear_pacientes(n_u_av, lambda a: np.where(a < 14, 1.6, 1.0))
        bu = self._bloco("U", idx, sortear_datas(r, "U", n_u_av, self.inicio, self.fim))
        bu["classificacao_risco"] = escolher(r, ["VERMELHO", "LARANJA", "AMARELO", "VERDE", "AZUL"],
                                             [1.5, 9, 30, 50, 9.5], n_u_av)
        # pais: urgência que antecede a internação (mesmo paciente)
        filhos = bi[via_ps]
        espera_ps = lognormal(r, 5 * 60, 0.7, n_pai).astype(int)  # minutos no PS
        bp = self._bloco("U", filhos["_idx"].to_numpy(),
                         filhos["dh_atendimento"].to_numpy() - espera_ps * MIN)
        bp["classificacao_risco"] = escolher(r, ["VERMELHO", "LARANJA", "AMARELO", "VERDE"],
                                             [12, 35, 40, 13], n_pai)
        bp["_filho"] = filhos["_ord"].to_numpy()
        blocos += [bu, bp]

        at = pd.concat(blocos, ignore_index=True)
        at = at[at["dh_atendimento"] >= np.datetime64(self.inicio)].copy()
        at = at.sort_values("dh_atendimento", kind="stable").reset_index(drop=True)
        at["atendimento_id"] = np.arange(1, len(at) + 1, dtype=np.int64)

        # liga internação -> urgência de origem
        pais = at[at["_filho"].notna()]
        pai_por_filho = pd.Series(pais["atendimento_id"].to_numpy(), index=pais["_filho"].astype(int).to_numpy())
        at["atendimento_pai_id"] = at["_ord"].map(pai_por_filho).astype("Int64")
        at.loc[pais.index, "motivo_alta_id"] = 5

        self.at = at
        self._especialidade_e_cid()
        self._altas_simples()

    def _bloco(self, tipo, idx, dh):
        r, n = self.rng, len(idx)
        pac = self.pac.iloc[idx]
        conv = pac["convenio_id"].to_numpy().copy()
        troca = r.random(n) < 0.10
        conv[troca] = r.choice(self.convenio.convenio_id, troca.sum(),
                               p=self.convenio.part / self.convenio.part.sum())
        if not hasattr(self, "_ord_seq"):
            self._ord_seq = 0
        ords = np.arange(self._ord_seq, self._ord_seq + n)
        self._ord_seq += n
        return pd.DataFrame({
            "_ord": ords,
            "_idx": idx,
            "paciente_id": pac["paciente_id"].to_numpy(),
            "estabelecimento_id": np.where(r.random(n) < 0.78, 1, 2),
            "tipo_atendimento": tipo,
            "dh_atendimento": dh,
            "convenio_id": conv,
            "origem_id": {"A": 1, "E": 7, "U": 0, "I": 0}[tipo] or None,
            "carater_id": 1 if tipo in "AE" else 2,
            "classificacao_risco": None,
            "_filho": np.nan,
            "motivo_alta_id": np.nan,
        })

    def _especialidade_e_cid(self):
        r, at = self.rng, self.at
        n = len(at)
        idade = self.pac["idade"].to_numpy()[at["_idx"]]
        sexo = self.pac["sexo"].to_numpy()[at["_idx"]]
        tipo = at["tipo_atendimento"].to_numpy()
        esp = np.zeros(n, dtype=int)

        def sortear(mask, opcoes, pesos):
            k = mask.sum()
            if k:
                esp[mask] = r.choice(opcoes, k, p=np.array(pesos) / sum(pesos))

        crianca = idade < 14
        gestante_possivel = (sexo == "F") & (idade >= 15) & (idade <= 45)
        neonato = idade < 1

        sortear((tipo == "A") & ~crianca, [1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
                [25, 12, 12, 6, 10, 6, 5, 7, 4, 7, 6])
        sortear((tipo == "A") & crianca, [2, 4, 8], [85, 10, 5])
        sortear(tipo == "E", [13, 14], [45, 55])
        sortear((tipo == "U") & ~crianca, [1, 4, 5, 3, 6], [62, 18, 8, 7, 5])
        sortear((tipo == "U") & crianca, [2, 4], [88, 12])
        sortear((tipo == "I") & ~crianca, [1, 5, 3, 4, 7, 8, 9, 10, 11, 12, 15],
                [28, 16, 10, 9, 6, 5, 6, 3, 4, 3, 10])
        sortear((tipo == "I") & crianca, [2], [1])
        # obstetrícia para mulheres em idade fértil
        obst = (tipo == "I") & gestante_possivel & (r.random(n) < 0.35)
        esp[obst] = 6
        esp[(tipo == "U") & gestante_possivel & (esp == 1) & (r.random(n) < 0.12)] = 6
        # sexo incompatível
        esp[(esp == 6) & (sexo == "M")] = 1
        esp[(esp == 12) & (sexo == "F")] = 11

        cid = np.empty(n, dtype=object)
        for e, mapa in ref.CID_POR_ESPECIALIDADE.items():
            m = esp == e
            if m.any():
                cid[m] = escolher(r, list(mapa), list(mapa.values()), m.sum())
        # ajustes clínicos de coerência
        cid[(cid == "C61") & (sexo == "F")] = "C50.9"
        cid[(cid == "N40") & (sexo == "F")] = "N39.0"
        cid[(cid == "P07.3") & ~neonato] = "J06.9"
        inverno = pd.DatetimeIndex(at["dh_atendimento"]).month.isin([5, 6, 7])
        resp = (tipo == "U") & inverno & np.isin(esp, [1, 2]) & (r.random(n) < 0.30)
        cid[resp] = np.where(crianca[resp], "J21.9", "J18.9")
        # 30% dos exames externos chegam sem CID
        cid[(tipo == "E") & (r.random(n) < 0.30)] = None

        prest = np.zeros(n, dtype=int)
        for e in np.unique(esp):
            m = esp == e
            pool = self.prest_por_esp.get(e)
            if pool is None:
                pool = self.prestador.loc[self.prestador.especialidade_id == e, "prestador_id"].to_numpy()
            prest[m] = r.choice(pool, m.sum())

        at["especialidade_id"] = esp
        at["cid_principal"] = cid
        at["prestador_id"] = prest
        at["_idade"] = idade
        at["_sexo"] = sexo

    def _altas_simples(self):
        r, at = self.rng, self.at
        n = len(at)
        tipo = at["tipo_atendimento"].to_numpy()
        risco = at["classificacao_risco"].to_numpy()
        dur = np.zeros(n)
        dur[tipo == "A"] = r.uniform(12, 45, (tipo == "A").sum())
        dur[tipo == "E"] = lognormal(r, 60, 0.6, (tipo == "E").sum())
        mu = tipo == "U"
        base = pd.Series(risco[mu]).map({"VERMELHO": 600, "LARANJA": 360, "AMARELO": 240,
                                         "VERDE": 120, "AZUL": 70}).to_numpy()
        dur[mu] = lognormal(r, 1, 0.6, mu.sum()) * base
        pai = at["motivo_alta_id"].to_numpy() == 5
        # urgências que viram internação: alta do PS = início da internação
        filhos_dh = at.set_index("_ord")["dh_atendimento"]
        dh = at["dh_atendimento"].to_numpy()
        alta = dh + (dur * 60).astype("timedelta64[s]")
        alta[pai] = filhos_dh.loc[at.loc[pai, "_filho"].astype(int)].to_numpy()
        alta[tipo == "I"] = np.datetime64("NaT", "ns")
        at["dh_alta"] = alta

        motivo = at["motivo_alta_id"].to_numpy(dtype=float, copy=True)
        motivo[(tipo == "A") | (tipo == "E")] = 1
        mu_av = mu & ~pai
        k = mu_av.sum()
        motivo[mu_av] = escolher(r, [1, 4, 6, 3], [93, 2, 3.5, 1.5], k).astype(float)
        grave = mu_av & (risco == "VERMELHO") & (r.random(n) < 0.06)
        motivo[grave] = 7
        at["motivo_alta_id"] = motivo
        at.loc[mu & ~pai, "origem_id"] = escolher(r, [2, 3, 4], [80, 12, 8], k)

    # ------------------------------------------------------------ leitos e internações
    def internacoes(self):
        r, at = self.rng, self.at
        mi = at["tipo_atendimento"].to_numpy() == "I"
        ints = at[mi]
        n = len(ints)
        idade = ints["_idade"].to_numpy()
        sexo = ints["_sexo"].to_numpy()
        esp = ints["especialidade_id"].to_numpy()
        conv_tipo = ints["convenio_id"].map(dict(zip(self.convenio.convenio_id, self.convenio.tipo))).to_numpy()

        def enfermaria(i):
            if idade[i] < 14:
                return "PED"
            if esp[i] == 6:
                return "MAT"
            if conv_tipo[i] != "SUS" and r.random() < 0.75:
                return "APTO"
            return "ENF_F" if sexo[i] == "F" else "ENF_M"

        # Trajetória de cada internação: lista de (classe, duração em horas)
        trajetos = []
        for i in range(n):
            enf = enfermaria(i)
            if idade[i] < 1 and r.random() < 0.35:
                t = [("UTIN", lognormal(r, 9 * 24, 0.7, 1)[0])]
                if r.random() < 0.8:
                    t.append(("PED", lognormal(r, 3 * 24, 0.6, 1)[0]))
            elif idade[i] >= 14 and (esp[i] == 15 or r.random() < 0.10):
                t = [("UTI", lognormal(r, 5 * 24, 0.8, 1)[0])]
                if r.random() < 0.85:
                    t.append((enf, lognormal(r, 4 * 24, 0.7, 1)[0]))
            elif idade[i] >= 14 and r.random() < 0.06:
                t = [("SEMI", lognormal(r, 3 * 24, 0.6, 1)[0]), (enf, lognormal(r, 3 * 24, 0.7, 1)[0])]
            else:
                dias = 2.2 if esp[i] == 6 else (3.5 if esp[i] in (5, 4, 12) else 4.5)
                t = [(enf, lognormal(r, dias * 24, 0.75, 1)[0])]
                if idade[i] >= 14 and r.random() < 0.05:  # piora clínica
                    t.append(("UTI", lognormal(r, 4 * 24, 0.8, 1)[0]))
                    if r.random() < 0.7:
                        t.append((enf, lognormal(r, 3 * 24, 0.7, 1)[0]))
            trajetos.append(t)

        # Dimensiona leitos por classe pela demanda do último ano (o de maior movimento),
        # mirando ~80% de ocupação. Nos anos anteriores a ocupação fica um pouco menor.
        periodo_h = 365 * 24
        ultimo_ano = ints["dh_atendimento"].to_numpy() >= np.datetime64(self.fim - pd.Timedelta(days=365))
        demanda = {}
        for t, recente in zip(trajetos, ultimo_ano):
            if recente:
                for c, h in t:
                    demanda[c] = demanda.get(c, 0) + h
        ocup = {"UTI": 0.85, "UTIN": 0.75, "SEMI": 0.80}
        qtd = {c: max(4, math.ceil(h / (periodo_h * ocup.get(c, 0.82)))) for c, h in demanda.items()}

        leitos, filas, lid = [], {}, 1
        unidade_id = {}
        for u, (c, (tipo_acom, nome_u, sx)) in enumerate(ref.CLASSES_LEITO.items(), start=1):
            unidade_id[c] = u
            filas[c] = []
            q = qtd.get(c, 4)
            prefixo = {"ENF_M": "CM", "ENF_F": "CF", "PED": "PD", "MAT": "MT", "APTO": "AP",
                       "SEMI": "SI", "UTI": "UT", "UTIN": "UN"}[c]
            ativacao = np.datetime64(self.inicio - pd.Timedelta(days=int(r.integers(200, 2000))), "D")
            for k in range(q):
                leitos.append((lid, u, tipo_acom, f"{prefixo}-{k + 1:03d}", sx, "A", ativacao, None))
                heapq.heappush(filas[c], (np.datetime64(self.inicio - pd.Timedelta(days=1)), lid))
                lid += 1
            # alguns leitos desativados antes do período (histórico de cadastro)
            for k in range(max(1, q // 15)):
                desat = ativacao + np.timedelta64(int(r.integers(30, 180)), "D")
                leitos.append((lid, u, tipo_acom, f"{prefixo}-X{k + 1:02d}", sx, "I", ativacao, desat))
                lid += 1
        self.unidades = pd.DataFrame(
            [(unidade_id[c], 1, nome_u, ta) for c, (ta, nome_u, _) in ref.CLASSES_LEITO.items()],
            columns=["unidade_id", "estabelecimento_id", "nome", "tipo_acomodacao_id"])
        self.leito = pd.DataFrame(leitos, columns=["leito_id", "unidade_id", "tipo_acomodacao_id", "codigo",
                                                   "sexo_permitido", "situacao", "dt_ativacao", "dt_desativacao"])

        # Alocação em ordem cronológica: se não há leito livre, o paciente espera
        ids = ints["atendimento_id"].to_numpy()
        inicio = ints["dh_atendimento"].to_numpy()
        eventos = [(inicio[i], i, 0) for i in range(n)]
        heapq.heapify(eventos)
        movs, ultimo_leito, fim_int = [], [None] * n, [None] * n
        while eventos:
            t, i, s = heapq.heappop(eventos)
            classe, horas = trajetos[i][s]
            livre, leito = heapq.heappop(filas[classe])
            entrada = max(t, livre)
            if entrada > self.corte:  # ainda aguardando leito na data de corte
                heapq.heappush(filas[classe], (livre, leito))
                fim_int[i] = None
                continue
            saida = entrada + np.timedelta64(int(horas * 60), "m")
            heapq.heappush(filas[classe], (saida + np.timedelta64(int(r.integers(30, 180)), "m"), leito))
            em_aberto = saida > self.corte
            movs.append((ids[i], leito, "ADMISSAO" if s == 0 else "TRANSFERENCIA", entrada,
                         None if em_aberto else saida))
            ultimo_leito[i] = leito
            if em_aberto:
                fim_int[i] = None
            elif s + 1 < len(trajetos[i]):
                heapq.heappush(eventos, (saida, i, s + 1))
            else:
                fim_int[i] = saida

        mov = pd.DataFrame(movs, columns=["atendimento_id", "leito_id", "tipo_movimento", "dh_entrada", "dh_saida"])
        mov = mov.sort_values(["dh_entrada", "atendimento_id"]).reset_index(drop=True)
        mov.insert(0, "movimentacao_id", np.arange(1, len(mov) + 1))
        self.mov = mov

        # Desfecho da internação
        uti = np.array([any(c in ("UTI", "UTIN") for c, _ in t) for t in trajetos])
        p_obito = 0.012 + 0.025 * (idade > 70) + 0.09 * uti
        obito = r.random(n) < p_obito
        motivo = np.where(obito, 7, escolher(r, [2, 3, 4, 6], [93, 3, 3.3, 0.7], n)).astype(float)
        alta = pd.to_datetime(pd.Series(fim_int, dtype="object"))
        motivo[alta.isna().to_numpy()] = np.nan
        obito &= alta.notna().to_numpy()

        at.loc[mi, "dh_alta"] = alta.to_numpy()
        at.loc[mi, "motivo_alta_id"] = motivo
        at.loc[mi, "leito_id"] = ultimo_leito
        at["sn_obito"] = at["motivo_alta_id"] == 7
        self._trajetos = dict(zip(ids, trajetos))
        self.qtd_leitos = qtd

        # Atendimentos ambulatoriais/externos/urgência que "passam" do corte ficam em aberto
        aberto = at["dh_alta"] > self.corte
        at.loc[aberto, "dh_alta"] = pd.NaT
        at.loc[aberto, "motivo_alta_id"] = np.nan
        at["sn_obito"] = at["motivo_alta_id"] == 7
        self._coerencia()

    def _coerencia(self):
        """Remove combinações impossíveis criadas pelo sorteio independente:
        atendimento durante uma internação do mesmo paciente e atendimento após o óbito."""
        at = self.at
        antes = len(at)
        fim = at["dh_alta"].fillna(pd.Timestamp(self.corte))
        ints = at.loc[at["tipo_atendimento"] == "I", ["paciente_id", "dh_atendimento", "atendimento_id"]].copy()
        ints["fim_int"] = fim[ints.index]
        ints = ints.rename(columns={"dh_atendimento": "ini_int", "atendimento_id": "int_id"}).sort_values("ini_int")
        base = at[["paciente_id", "dh_atendimento", "atendimento_id"]].sort_values("dh_atendimento")
        cruz = pd.merge_asof(base, ints, left_on="dh_atendimento", right_on="ini_int", by="paciente_id",
                             allow_exact_matches=True, direction="backward")
        # a internação anterior ainda estava em curso (e não é o próprio atendimento)
        sobrepoe = (cruz["int_id"] != cruz["atendimento_id"]) & (cruz["dh_atendimento"] < cruz["fim_int"])
        # a urgência que originou a internação termina exatamente no início dela: não é conflito
        sobrepoe &= ~cruz["atendimento_id"].isin(at["atendimento_pai_id"].dropna())
        remover = set(cruz.loc[sobrepoe, "atendimento_id"])

        # óbito: nada do paciente depois dele
        ob = at[at["sn_obito"]].groupby("paciente_id")["dh_alta"].min()
        dh_ob = at["paciente_id"].map(ob)
        remover |= set(at.loc[at["dh_atendimento"] > dh_ob, "atendimento_id"])

        # urgências cuja internação filha foi removida também saem
        filhos_removidos = at["atendimento_id"].isin(remover) & at["atendimento_pai_id"].notna()
        remover |= set(at.loc[filhos_removidos, "atendimento_pai_id"].astype("int64"))
        manter = ~at["atendimento_id"].isin(remover)
        self.at = at[manter].reset_index(drop=True)
        mov = self.mov[self.mov["atendimento_id"].isin(self.at["atendimento_id"])].reset_index(drop=True)
        mov["movimentacao_id"] = np.arange(1, len(mov) + 1)
        self.mov = mov
        print(f"  coerência: {antes - len(self.at):,} atendimentos impossíveis descartados")

    # ------------------------------------------------------------ cadastro final do paciente
    def pacientes_final(self):
        r, at, pac = self.rng, self.at, self.pac
        primeiro = at.groupby("paciente_id")["dh_atendimento"].min()
        n = len(pac)
        cad = pac["paciente_id"].map(primeiro)
        sem = cad.isna()
        # pacientes só cadastrados (sem atendimento): data aleatória no período
        dias = (self.fim - self.inicio).days
        cad[sem] = self.inicio + pd.to_timedelta(r.integers(0, dias, sem.sum()), unit="D") \
            + pd.to_timedelta(r.integers(7 * 60, 18 * 60, sem.sum()), unit="m")
        cad = pd.to_datetime(cad) - pd.to_timedelta(r.integers(3, 25, n), unit="m")
        nasc = (cad - pd.to_timedelta((pac["idade"] * 365.25).round(), unit="D")).dt.normalize()

        fem = pac["sexo"].to_numpy() == "F"
        prim = np.where(fem, r.choice(ref.NOMES_F, n), r.choice(ref.NOMES_M, n))
        s1, s2 = r.choice(ref.SOBRENOMES, n), r.choice(ref.SOBRENOMES, n)
        nome = pd.Series(prim) + " " + pd.Series(s1) + " " + pd.Series(s2)
        social = np.full(n, None, dtype=object)
        ms = r.random(n) < 0.003
        oposto = np.where(fem, r.choice(ref.NOMES_M, n), r.choice(ref.NOMES_F, n))
        social[ms] = (pd.Series(oposto[ms]) + " " + pd.Series(s2[ms])).to_numpy()

        estado_civil = np.where(pac["idade"] < 18, "S", escolher(r, list("SCDVU"), [35, 40, 8, 7, 10], n))
        sangue = escolher(r, ["O+", "A+", "B+", "AB+", "O-", "A-", "B-", "AB-"],
                          [36, 34, 8, 2.5, 9, 8, 2, 0.5], n)
        sangue[r.random(n) < 0.4] = None
        doc_ficticio = r.integers(10**10, 10**11, n)
        doc_hash = [hashlib.sha256(f"FIC{d}".encode()).hexdigest() for d in doc_ficticio]

        obitos = at.loc[at["sn_obito"], "paciente_id"].unique()
        self.paciente_df = pd.DataFrame({
            "paciente_id": pac["paciente_id"],
            "nome": nome,
            "nome_social": social,
            "sexo": pac["sexo"],
            "dt_nascimento": nasc.dt.date,
            "estado_civil": estado_civil,
            "tipo_sanguineo": sangue,
            "cidade_id": pac["cidade_id"],
            "documento_hash": doc_hash,
            "dt_cadastro": cad,
            "ativo": ~pac["paciente_id"].isin(obitos),
        })

    # ------------------------------------------------------------ faturamento
    def faturamento(self):
        r, at = self.rng, self.at
        n = len(at)
        fator = at["convenio_id"].map(dict(zip(self.convenio.convenio_id, self.convenio.fator_preco))).to_numpy()
        tipo = at["tipo_atendimento"].to_numpy()
        dh = at["dh_atendimento"].to_numpy()
        fim = at["dh_alta"].to_numpy()
        fim_ef = np.where(pd.isna(fim), self.corte, fim)

        itens = []  # (linha do atendimento, procedimento, quantidade, deslocamento em minutos)

        def lote(mask, codigos, pesos, qtd_min, qtd_max, quant=1.0, desloc=None):
            linhas = np.flatnonzero(mask)
            if not len(linhas):
                return
            k = r.integers(qtd_min, qtd_max + 1, len(linhas))
            rep = np.repeat(linhas, k)
            proc = escolher(r, codigos, pesos, len(rep))
            q = quant if np.isscalar(quant) else np.repeat(quant, k)
            dur_min = (fim_ef[rep] - dh[rep]) / MIN
            off = r.random(len(rep)) * np.maximum(dur_min, 1) if desloc is None else np.full(len(rep), desloc)
            itens.append(pd.DataFrame({"linha": rep, "proc": proc, "qtd": q, "off": off}))

        lab = ["LAB001", "LAB002", "LAB003", "LAB004", "LAB005", "LAB006", "LAB007", "LAB008"]
        lab_p = [25, 18, 15, 12, 12, 4, 6, 8]
        img = ["IMG001", "IMG002", "IMG003", "IMG004", "IMG005", "IMG006", "IMG007"]
        img_p = [30, 18, 12, 8, 5, 20, 7]
        mat = ["MAT001", "MAT002", "MAT003", "MAT004", "MAT005"]
        mat_p = [30, 15, 30, 15, 10]

        A, E, U, I = (tipo == x for x in "AEUI")
        lote(A, ["CON001"], [1], 1, 1, desloc=0)
        lote(A & (r.random(n) < 0.3), lab + img, lab_p + img_p, 1, 2)
        lote(E, lab + img, [p * 2 for p in lab_p] + img_p, 1, 4)
        lote(U, ["CON002"], [1], 1, 1, desloc=0)
        lote(U & (r.random(n) < 0.65), lab + img, lab_p + img_p, 1, 6)
        lote(U & (r.random(n) < 0.70), mat, mat_p, 1, 3)
        dur_h = (fim_ef - dh) / np.timedelta64(1, "h")
        lote(U & (dur_h > 4), ["TAX001"], [1], 1, 1)

        # Internação: diárias por segmento, visitas, exames, matmed e cirurgia
        mi = np.flatnonzero(I)
        dias = np.maximum(np.ceil(dur_h[mi] / 24), 1)
        lote(I, ["CON003"], [1], 1, 1, quant=dias, desloc=0)
        k_ex = np.minimum((dias * 1.5).astype(int) + 1, 30)
        k_mat = np.minimum((dias * 2).astype(int) + 1, 40)
        for k_arr, cods, pesos in ((k_ex, lab + img, lab_p + img_p), (k_mat, mat, mat_p)):
            rep = np.repeat(mi, k_arr)
            dur_min = (fim_ef[rep] - dh[rep]) / MIN
            itens.append(pd.DataFrame({"linha": rep, "proc": escolher(r, cods, pesos, len(rep)),
                                       "qtd": r.integers(1, 4, len(rep)).astype(float),
                                       "off": r.random(len(rep)) * np.maximum(dur_min, 1)}))
        cid = at["cid_principal"].to_numpy()
        cir = np.array([ref.CIRURGIA_POR_CID.get(c) if isinstance(c, str) else None for c in cid], dtype=object)
        mc = I & pd.notna(cir) & (r.random(n) < 0.85)
        linhas = np.flatnonzero(mc)
        itens.append(pd.DataFrame({"linha": linhas, "proc": cir[linhas], "qtd": 1.0,
                                   "off": r.uniform(120, 1440, len(linhas))}))
        itens.append(pd.DataFrame({"linha": linhas, "proc": "TAX002", "qtd": 1.0,
                                   "off": r.uniform(120, 1440, len(linhas))}))

        # diárias a partir da movimentação de leitos
        diaria_por_acom = {1: "DIA001", 2: "DIA002", 3: "DIA003", 4: "DIA004", 5: "DIA005"}
        mv = self.mov.merge(self.leito[["leito_id", "tipo_acomodacao_id"]], on="leito_id")
        linha_por_id = pd.Series(np.arange(n), index=at["atendimento_id"])
        saida = mv["dh_saida"].fillna(pd.Timestamp(self.corte))
        horas = (saida - mv["dh_entrada"]).dt.total_seconds() / 3600
        linha_mv = linha_por_id.loc[mv["atendimento_id"]].to_numpy()
        itens.append(pd.DataFrame({
            "linha": linha_mv,
            "proc": mv["tipo_acomodacao_id"].map(diaria_por_acom).to_numpy(),
            "qtd": np.maximum(np.ceil(horas / 24), 1).to_numpy(),
            "off": ((mv["dh_entrada"].to_numpy() - dh[linha_mv]) / MIN),
        }))

        it = pd.concat(itens, ignore_index=True)
        valor_ref = dict(zip(self.proc.procedimento_codigo, self.proc.valor_referencia))
        unit = it["proc"].map(valor_ref).to_numpy() * fator[it["linha"]] * r.uniform(0.97, 1.03, len(it))
        it["vl_unitario"] = np.round(unit, 2)
        it["vl_total"] = np.round(it["vl_unitario"] * it["qtd"], 2)
        lanc = dh[it["linha"]] + (it["off"].to_numpy() * 60).astype("timedelta64[s]")
        it["dh_lancamento"] = np.minimum(lanc, fim_ef[it["linha"]].astype(lanc.dtype)).astype("datetime64[s]")
        it = it.sort_values(["linha", "dh_lancamento"]).reset_index(drop=True)
        it["conta_id"] = at["atendimento_id"].to_numpy()[it["linha"]]
        it.insert(0, "conta_item_id", np.arange(1, len(it) + 1))

        # Conta: uma por atendimento
        total = it.groupby("conta_id")["vl_total"].sum()
        alta = pd.to_datetime(at["dh_alta"])
        dt_fech = (alta + pd.to_timedelta(r.integers(1, 15, n), unit="D")).dt.normalize()
        status = np.where(alta.isna(), "ABERTA",
                          np.where(dt_fech > pd.Timestamp(self.corte), "ABERTA",
                                   np.where(dt_fech > pd.Timestamp(self.corte) - pd.Timedelta(days=35),
                                            "FECHADA", "FATURADA")))
        dt_fech = dt_fech.where(status != "ABERTA")
        vl = at["atendimento_id"].map(total).fillna(0).round(2).to_numpy()
        sus = at["convenio_id"].to_numpy() == 1
        tem_glosa = (status == "FATURADA") & (r.random(n) < np.where(sus, 0.40, 0.28))
        glosa = np.where(tem_glosa, np.round(vl * r.uniform(0.03, 0.22, n), 2), 0.0)
        self.conta = pd.DataFrame({
            "conta_id": at["atendimento_id"], "atendimento_id": at["atendimento_id"],
            "convenio_id": at["convenio_id"], "status": status,
            "dt_fechamento": dt_fech.dt.date, "vl_total": vl, "vl_glosa": glosa,
        })
        self.conta_item = it.rename(columns={"proc": "procedimento_codigo", "qtd": "quantidade"})[
            ["conta_item_id", "conta_id", "procedimento_codigo", "dh_lancamento", "quantidade",
             "vl_unitario", "vl_total"]]

    # ------------------------------------------------------------ exportação
    def exportar(self):
        p = self.saida
        print(f"Gravando CSVs em {p.resolve()}")
        salvar(self.cidade.drop(columns="peso"), p, "cidade")
        salvar(self.estab, p, "estabelecimento")
        salvar(self.convenio.drop(columns="part"), p, "convenio")
        salvar(self.plano, p, "plano")
        salvar(self.esp.drop(columns="qtd"), p, "especialidade")
        salvar(self.prestador, p, "prestador")
        salvar(self.cid, p, "cid")
        salvar(pd.DataFrame(ref.ORIGENS, columns=["origem_id", "nome"]), p, "origem_atendimento")
        salvar(pd.DataFrame(ref.CARATERES, columns=["carater_id", "nome"]), p, "carater_atendimento")
        salvar(pd.DataFrame(ref.MOTIVOS_ALTA, columns=["motivo_alta_id", "nome", "sn_obito"]), p, "motivo_alta")
        salvar(pd.DataFrame(ref.TIPOS_ACOMODACAO, columns=["tipo_acomodacao_id", "nome", "sn_uti"]), p, "tipo_acomodacao")
        salvar(self.unidades, p, "unidade_internacao")
        salvar(self.leito, p, "leito")
        salvar(self.proc, p, "procedimento")
        salvar(self.paciente_df, p, "paciente")

        at = self.at
        # plano coerente com o convênio
        planos = self.plano.groupby("convenio_id")["plano_id"].apply(list).to_dict()
        conv = at["convenio_id"].to_numpy()
        plano = np.zeros(len(at), dtype=int)
        for c, lista in planos.items():
            m = conv == c
            plano[m] = self.rng.choice(lista, m.sum())
        out = pd.DataFrame({
            "atendimento_id": at["atendimento_id"],
            "paciente_id": at["paciente_id"],
            "estabelecimento_id": np.where(at["tipo_atendimento"] == "I", 1, at["estabelecimento_id"]),
            "tipo_atendimento": at["tipo_atendimento"],
            "dh_atendimento": pd.to_datetime(at["dh_atendimento"]).dt.floor("s"),
            "dh_alta": pd.to_datetime(at["dh_alta"]).dt.floor("s"),
            "convenio_id": at["convenio_id"],
            "plano_id": plano,
            "prestador_id": at["prestador_id"],
            "especialidade_id": at["especialidade_id"],
            "cid_principal": at["cid_principal"],
            "origem_id": pd.to_numeric(at["origem_id"]).astype("Int64"),
            "carater_id": at["carater_id"].astype("Int64"),
            "motivo_alta_id": at["motivo_alta_id"].astype("Int64"),
            "leito_id": at.get("leito_id", pd.Series(dtype="Int64")).astype("Int64"),
            "atendimento_pai_id": at["atendimento_pai_id"],
            "classificacao_risco": at["classificacao_risco"],
            "sn_obito": at["sn_obito"],
        })
        salvar(out, p, "atendimento")
        mov = self.mov.copy()
        mov["dh_entrada"] = pd.to_datetime(mov["dh_entrada"]).dt.floor("s")
        mov["dh_saida"] = pd.to_datetime(mov["dh_saida"]).dt.floor("s")
        salvar(mov, p, "movimentacao_leito")
        salvar(self.conta, p, "conta")
        salvar(self.conta_item, p, "conta_item")


def main():
    ap = argparse.ArgumentParser(description="Gera a base hospitalar fictícia em CSV.")
    ap.add_argument("--pacientes", type=int, default=50_000, help="Quantidade de pacientes (padrão 50.000)")
    ap.add_argument("--atend-por-paciente", type=float, default=7.0,
                    help="Média de atendimentos por paciente no período (padrão 7)")
    ap.add_argument("--inicio", default="2021-01-01")
    ap.add_argument("--fim", default="2025-12-31")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--saida", default="dados")
    args = ap.parse_args()

    t0 = time.time()
    g = Gerador(args)
    for etapa in (g.referencias, g.pacientes_base, g.atendimentos, g.internacoes,
                  g.pacientes_final, g.faturamento, g.exportar):
        t = time.time()
        etapa()
        print(f"[{etapa.__name__}] {time.time() - t:.1f}s")
    print("Leitos ativos por classe:", g.qtd_leitos)
    print(f"Concluído em {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
