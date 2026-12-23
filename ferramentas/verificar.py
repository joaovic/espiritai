#!/usr/bin/env python3
"""Verificador do EspiritAI (Camadas 0 a 5).

Valida:
  * Camada 0 (fontes/): índice de blocos literais extraídos (*.jsonl);
  * Camadas 1–4 (conhecimento/): Proposicao, Conceito, Principio, Meta,
    Teorema, Axioma, Premissa e Definicao — frontmatter, status, escopos,
    suporte de princípios, arestas tipadas, coerência de 'contradiz', DAG
    acíclico de provas, fechamento, propagação de revogação e fidelidade
    literal das citações contra a Camada 0;
  * Camada 5 (verificacoes/): relatórios de verificação, afirmações atômicas,
    vereditos permitidos e trava anti-alucinação de bloco_id.

Uso:
    python3 ferramentas/verificar.py [--index] [--dag] [--json] [--estrito]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
EXCLUIR_CONHECIMENTO = {"index.md", "log.md", "regras.md", "README.md"}
EXCLUIR_VERIFICACOES = {"index.md", "log.md", "README.md"}

TIPOS_CONHECIMENTO = {
    "Proposicao",
    "Conceito",
    "Principio",
    "Meta",
    "Teorema",
    "Axioma",
    "Premissa",
    "Definicao",
}

STATUS = {
    "Proposicao": {"aceito", "revisar", "revogado"},
    "Conceito": {"aceito", "revisar", "obsoleto"},
    "Principio": {"aceito", "revisar", "revogado"},
    "Meta": {"aceito", "conjectura", "a_reverificar", "revogado"},
    "Teorema": {"provado", "conjectura", "refutado", "a_reverificar", "obsoleto"},
    "Axioma": {"aceito", "revogado"},
    "Premissa": {"aceito", "refutado"},
    "Definicao": {"aceito", "obsoleto"},
}

ESCOPOS = {
    "logica",
    "metafisica",
    "doutrina",
    "moral",
    "mediunidade",
    "empirico",
    "epistemologia",
    "antropologia",
    "operacional",
}

VOZES = {
    "espiritos",
    "mensagem_mediunica",
    "comentario_kardec",
    "exposicao_kardec",
    "introducao",
    "prolegomenos",
    "conclusao",
    "nota_rodape",
    "nota_editora",
}

MODALIDADES = {
    "categorica",
    "provavel",
    "condicional",
    "incognoscivel",
    "alegorica",
}

POLARIDADES = {"afirma", "nega", "indeterminado"}

RELACOES = {
    "refina",
    "pressupoe",
    "confirma",
    "detalha",
    "revisa",
    "tensao",
    "contradiz",
    "exemplifica",
    "relacionado",
    "distinto_de",
    "subconceito_de",
    "contrasta_com",
}

TIPOS_INCOMPATIBILIDADE = {"contradicao_direta", "contradicao_derivada", "tensao"}

VEREDITOS = {
    "COMPATIVEL",
    "COMPATIVEL_COM_RESSALVAS",
    "INCOMPATIVEL_DIRETO",
    "INCOMPATIVEL_DERIVADO",
    "TENSAO",
    "NAO_ABORDADO",
    "FORA_DO_ESCOPO",
    "COBERTURA_INSUFICIENTE",
}

CONFIANCAS = {"alta", "media", "baixa"}
TIPOS_AFIRMACAO = {"doutrinaria", "empirica", "normativa", "mista"}

OBRIGATORIOS_CONHECIMENTO = ("type", "id", "title", "status", "scope")
ATIVOS = {"aceito", "provado"}

# Regras de inferência de Teorema.proof: aridade esperada; None = variável (>= 2)
REGRAS = {
    "hipotese": 0,
    "premissa": 1,
    "definicao": 1,
    "modus_ponens": 2,
    "modus_tollens": 2,
    "instanciacao": 1,
    "contraposicao": 1,
    "silogismo_hipotetico": 2,
    "conjuncao": 2,
    "simplificacao": 1,
    "aplicacao_esquema": None,
    "reducao_ao_absurdo": 2,
    "contradicao": 2,
}

ID_RE = re.compile(r"^[A-Z][A-Z0-9_-]*$")
BLOCO_CORPO_RE = re.compile(
    r"\b([A-Z]{2,6}-(?:"
    r"q\d{4}-\d+"
    r"|i\d{4}-\d+"
    r"|c\d{2}-i\d{4}-\d+"
    r"|c\d{2}-intro-\d+"
    r"|p\d+c\d{2}-i\d{4}-\d+"
    r"|p\d+c\d{2}-e\d{2}-\d+"
    r"|p\d+c\d{2}-intro-\d+"
    r"|cap\d{2}-\d+"
    r"|prolegomenos-\d+"
    r"|prefacio-\d+"
    r"|introducao(?:#[IVXL]+)?-\d+"
    r"|conclusao(?:#[IVXL]+)?-\d+"
    r"|P\d+C\d+-\d+"
    r"|rodape-\d+-\d+"
    r"|nota_editora-\d+"
    r"|notas_editora-\d+"
    r"|nota_explicativa-\d+"
    r"))\b"
)


def normalizar(texto: str) -> str:
    texto = str(texto).strip().lower()
    texto = re.sub(r"\s+", " ", texto)
    return texto.rstrip(".")


def normalizar_citacao(texto: str) -> str:
    """Normalização branda para conferir subcadeias literais contra a Camada 0."""
    t = str(texto).replace("\u00ad", "-").replace("\u037e", ";")
    t = t.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    t = re.sub(r"\s+", " ", t).strip().lower()
    return t


def conferir_citacao_literal(citacao: str, texto_blocos: str) -> bool:
    """Confere se cada trecho de `citacao` (separado por `[...]` ou `...`) ocorre em `texto_blocos`."""
    alvo = normalizar_citacao(texto_blocos)
    trechos = re.split(r"\[\.{3}\]|\.{3}|…", str(citacao))
    uteis = []
    for tr in trechos:
        limpo = normalizar_citacao(tr).strip(' "\'()[].,;:')
        if limpo:
            uteis.append(limpo)
    if not uteis:
        return False
    return all(tr in alvo for tr in uteis)


# ---------------------------------------------------------------------------
# Leitores
# ---------------------------------------------------------------------------

def ler_fontes(raiz: Path):
    """Carrega todos os blocos literais da Camada 0 (fontes/*/*.jsonl)."""
    pasta = raiz / "fontes"
    blocos: dict[str, dict] = {}
    obras: set[str] = set()
    erros: list[str] = []
    if not pasta.exists():
        return blocos, obras, erros

    for arq in sorted(pasta.glob("*/*.jsonl")):
        obra_dir = arq.parent.name
        obras.add(obra_dir)
        for num_linha, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), start=1):
            if not linha.strip():
                continue
            try:
                rec = json.loads(linha)
            except json.JSONDecodeError as exc:
                erros.append(f"{arq}:{num_linha}: JSON inválido: {exc}")
                continue
            obra = rec.get("obra") or obra_dir
            obras.add(obra)
            for b in rec.get("blocos") or []:
                bid = b.get("id")
                if not bid:
                    continue
                blocos[bid] = {
                    "obra": obra,
                    "tipo": b.get("tipo"),
                    "texto": b.get("texto", ""),
                    "arquivo": arq,
                }
    return blocos, obras, erros


def ler_pasta_md(pasta: Path, excluir: set[str]):
    """Lê arquivos Markdown com frontmatter YAML de uma pasta."""
    itens: list[tuple[Path, dict, str]] = []
    sem_fm: list[Path] = []
    fm_inv: list[Path] = []
    if not pasta.exists():
        return itens, sem_fm, fm_inv

    for caminho in sorted(pasta.rglob("*.md")):
        rel = caminho.relative_to(pasta).as_posix()
        if rel in excluir or caminho.name in excluir:
            continue
        texto = caminho.read_text(encoding="utf-8")
        if not texto.startswith("---"):
            sem_fm.append(caminho)
            continue
        partes = texto.split("---", 2)
        if len(partes) < 3:
            fm_inv.append(caminho)
            continue
        try:
            dados = yaml.safe_load(partes[1])
        except yaml.YAMLError:
            fm_inv.append(caminho)
            continue
        if not isinstance(dados, dict):
            fm_inv.append(caminho)
            continue
        dados["__arquivo__"] = caminho
        itens.append((caminho, dados, partes[2]))
    return itens, sem_fm, fm_inv


def extrair_blocos_proposicao(fonte: dict) -> list[str]:
    bids: list[str] = []
    if isinstance(fonte.get("bloco_id"), str) and fonte["bloco_id"].strip():
        bids.append(fonte["bloco_id"].strip())
    if isinstance(fonte.get("blocos"), list):
        for b in fonte["blocos"]:
            if isinstance(b, str) and b.strip():
                bids.append(b.strip())
    return bids


def nivel_de_no(c: dict) -> int | None:
    tipo = c.get("type")
    if tipo == "Proposicao":
        f = c.get("fonte")
        return f.get("nivel") if isinstance(f, dict) else None
    if tipo == "Principio":
        return c.get("nivel_autoridade")
    if tipo == "Axioma" and str(c.get("id", "")).startswith("R"):
        return 1
    return None


# ---------------------------------------------------------------------------
# Verificação completa
# ---------------------------------------------------------------------------

def verificar(raiz: Path = RAIZ):
    bundle = raiz / "conhecimento"
    pasta_verif = raiz / "verificacoes"
    erros: list[str] = []
    avisos: list[str] = []

    blocos, obras, erros_fontes = ler_fontes(raiz)
    erros.extend(erros_fontes)

    # --- 1. Carregar nós de conhecimento/ ---
    itens_c, sem_fm_c, fm_inv_c = ler_pasta_md(bundle, EXCLUIR_CONHECIMENTO)
    for p in sem_fm_c + fm_inv_c:
        erros.append(f"{p}: frontmatter YAML ausente ou inválido")

    conceitos: dict[str, dict] = {}
    corpos_c: dict[str, str] = {}
    for caminho, dados, corpo in itens_c:
        ident = dados.get("id")
        if ident in conceitos:
            erros.append(f"ID duplicado {ident!r}: {conceitos[ident]['__arquivo__']} e {caminho}")
        else:
            conceitos[ident] = dados
            corpos_c[ident] = corpo

    # --- 2. Carregar verificacoes/ ---
    itens_v, sem_fm_v, fm_inv_v = ler_pasta_md(pasta_verif, EXCLUIR_VERIFICACOES)
    for p in sem_fm_v + fm_inv_v:
        erros.append(f"{p}: frontmatter YAML ausente ou inválido")

    verificacoes: dict[str, dict] = {}
    corpos_v: dict[str, str] = {}
    for caminho, dados, corpo in itens_v:
        ident = dados.get("id")
        if ident in verificacoes:
            erros.append(f"ID duplicado {ident!r}: {verificacoes[ident]['__arquivo__']} e {caminho}")
        elif ident in conceitos:
            erros.append(f"ID duplicado {ident!r}: {conceitos[ident]['__arquivo__']} e {caminho}")
        else:
            verificacoes[ident] = dados
            corpos_v[ident] = corpo

    # --- 3. Validar nós de conhecimento/ ---
    legado_sem_enunciado: list[str] = []

    for ident, c in conceitos.items():
        arq = c["__arquivo__"]
        for campo in OBRIGATORIOS_CONHECIMENTO:
            if campo not in c or c[campo] in (None, ""):
                erros.append(f"{arq}: campo obrigatório ausente: {campo}")

        if not isinstance(ident, str) or not ID_RE.match(ident or ""):
            erros.append(f"{arq}: ID inválido {ident!r} (use A-Z, 0-9, _ e -)")

        tipo = c.get("type")
        if tipo not in TIPOS_CONHECIMENTO:
            erros.append(f"{arq}: tipo desconhecido {tipo!r} (permitidos: {sorted(TIPOS_CONHECIMENTO)})")
            continue

        status = c.get("status")
        if status not in STATUS[tipo]:
            erros.append(
                f"{arq}: status {status!r} não permitido para {tipo} "
                f"(permitidos: {sorted(STATUS[tipo])})"
            )

        scope = c.get("scope")
        if scope and scope not in ESCOPOS:
            erros.append(f"{arq}: scope desconhecido {scope!r} (permitidos: {sorted(ESCOPOS)})")

        deps = c.get("depends_on")
        if deps is not None and not isinstance(deps, list):
            erros.append(f"{arq}: depends_on deve ser lista")

        # Checagens específicas por tipo
        if tipo == "Proposicao":
            if not c.get("enunciado"):
                erros.append(f"{arq}: Proposicao exige 'enunciado'")
            cit = c.get("citacao")
            if not cit or not isinstance(cit, str):
                erros.append(f"{arq}: Proposicao exige 'citacao' literal")
            voz = c.get("voz")
            if voz not in VOZES:
                erros.append(f"{arq}: voz inválida {voz!r} (permitidas: {sorted(VOZES)})")
            mod = c.get("modalidade")
            if mod not in MODALIDADES:
                erros.append(f"{arq}: modalidade inválida {mod!r} (permitidas: {sorted(MODALIDADES)})")
            pol = c.get("polaridade")
            if pol not in POLARIDADES:
                erros.append(f"{arq}: polaridade inválida {pol!r} (permitidas: {sorted(POLARIDADES)})")

            fonte = c.get("fonte")
            if not isinstance(fonte, dict):
                erros.append(f"{arq}: Proposicao exige 'fonte' como objeto")
            else:
                obra = fonte.get("obra")
                if not obra:
                    erros.append(f"{arq}: fonte.obra obrigatório")
                elif obras and obra not in obras:
                    erros.append(f"{arq}: fonte.obra {obra!r} não encontrada em fontes/ ({sorted(obras)})")
                if fonte.get("nivel") not in (1, 2):
                    erros.append(f"{arq}: fonte.nivel deve ser 1 ou 2 (veio {fonte.get('nivel')!r})")
                bids = extrair_blocos_proposicao(fonte)
                if not bids:
                    erros.append(f"{arq}: fonte exige 'bloco_id' ou 'blocos'")
                else:
                    textos_bloco = []
                    todos_ok = True
                    for bid in bids:
                        if bid not in blocos:
                            erros.append(f"{arq}: bloco_id inexistente na Camada 0: {bid!r}")
                            todos_ok = False
                        else:
                            if obra and blocos[bid]["obra"] != obra:
                                erros.append(
                                    f"{arq}: bloco_id {bid!r} pertence à obra "
                                    f"{blocos[bid]['obra']!r}, não a {obra!r}"
                                )
                            textos_bloco.append(blocos[bid]["texto"])
                    if todos_ok and cit and isinstance(cit, str):
                        if not conferir_citacao_literal(cit, " ".join(textos_bloco)):
                            erros.append(
                                f"{arq}: 'citacao' não confere literalmente com o(s) bloco(s) {bids}"
                            )

            conc_refs = c.get("conceitos")
            if conc_refs is None:
                avisos.append(f"{arq}: Proposicao sem lista 'conceitos'")
            elif not isinstance(conc_refs, list):
                erros.append(f"{arq}: conceitos deve ser lista")
            elif not conc_refs and status == "aceito":
                avisos.append(f"{arq}: Proposicao aceita sem conceitos associados")
            else:
                for cid in conc_refs:
                    if cid not in conceitos:
                        erros.append(f"{arq}: conceito {cid!r} não existe")
                    elif conceitos[cid].get("type") != "Conceito":
                        erros.append(f"{arq}: referência em conceitos {cid!r} não é do tipo Conceito")

            derivs = c.get("derivavel_de") or []
            if not isinstance(derivs, list):
                erros.append(f"{arq}: derivavel_de deve ser lista")
            else:
                for tid in derivs:
                    if tid not in conceitos:
                        erros.append(f"{arq}: derivavel_de refere {tid!r}, que não existe")
                    elif conceitos[tid].get("type") != "Teorema":
                        erros.append(f"{arq}: derivavel_de refere {tid!r}, que não é Teorema")

        elif tipo == "Conceito":
            if not c.get("enunciado"):
                erros.append(f"{arq}: Conceito exige 'enunciado'")
            brefs = c.get("blocos_referencia") or []
            if not isinstance(brefs, list):
                erros.append(f"{arq}: blocos_referencia deve ser lista")
            else:
                for bid in brefs:
                    if bid not in blocos:
                        erros.append(f"{arq}: bloco_id inexistente na Camada 0: {bid!r}")

        elif tipo == "Principio":
            if not c.get("enunciado"):
                erros.append(f"{arq}: Principio exige 'enunciado'")
            if c.get("nivel_autoridade") not in (1, 2):
                erros.append(
                    f"{arq}: Principio exige 'nivel_autoridade' 1 ou 2 "
                    f"(veio {c.get('nivel_autoridade')!r})"
                )
            suporte = c.get("suporte")
            if not isinstance(suporte, list):
                erros.append(f"{arq}: Principio exige 'suporte' como lista")
            else:
                if status == "aceito" and not suporte:
                    erros.append(f"{arq}: Principio aceito exige ao menos um nó em 'suporte'")
                for sid in suporte:
                    if sid not in conceitos:
                        erros.append(f"{arq}: suporte refere {sid!r}, que não existe")
                    elif status == "aceito" and conceitos[sid].get("status") not in ATIVOS:
                        erros.append(
                            f"{arq}: Principio aceito suportado por {sid} "
                            f"com status {conceitos[sid].get('status')!r}"
                        )
            conc_refs = c.get("conceitos")
            if not conc_refs:
                if status == "aceito":
                    avisos.append(f"{arq}: Principio aceito sem 'conceitos'")
            elif not isinstance(conc_refs, list):
                erros.append(f"{arq}: conceitos deve ser lista")
            else:
                for cid in conc_refs:
                    if cid not in conceitos:
                        erros.append(f"{arq}: conceito {cid!r} não existe")
                    elif conceitos[cid].get("type") != "Conceito":
                        erros.append(f"{arq}: referência em conceitos {cid!r} não é do tipo Conceito")
            incomps = c.get("incompativel_com") or []
            if not isinstance(incomps, list):
                erros.append(f"{arq}: incompativel_com deve ser lista")
            else:
                for idx, item in enumerate(incomps, start=1):
                    if not isinstance(item, dict) or not item.get("tese"):
                        erros.append(f"{arq}: incompativel_com[{idx}] exige objeto com 'tese'")
                    elif item.get("tipo") not in TIPOS_INCOMPATIBILIDADE:
                        erros.append(
                            f"{arq}: incompativel_com[{idx}] tipo inválido {item.get('tipo')!r} "
                            f"(permitidos: {sorted(TIPOS_INCOMPATIBILIDADE)})"
                        )

        elif tipo == "Meta":
            brefs = c.get("blocos_referencia") or []
            if not isinstance(brefs, list):
                erros.append(f"{arq}: blocos_referencia deve ser lista")
            else:
                for bid in brefs:
                    if bid not in blocos:
                        erros.append(f"{arq}: bloco_id inexistente na Camada 0: {bid!r}")
            if status == "aceito" and not c.get("enunciado"):
                legado_sem_enunciado.append(str(ident))

        elif tipo == "Teorema":
            if not c.get("enunciado"):
                erros.append(f"{arq}: teorema exige 'enunciado'")
            if status == "provado" and not c.get("proof"):
                erros.append(f"{arq}: teorema provado exige 'proof' (livro de prova)")

        else:  # Axioma, Premissa, Definicao
            if status == "aceito" and not c.get("enunciado"):
                legado_sem_enunciado.append(str(ident))

        # Validar arestas tipadas (relacoes)
        rels = c.get("relacoes") or []
        if not isinstance(rels, list):
            erros.append(f"{arq}: relacoes deve ser lista")
        else:
            for idx, r in enumerate(rels, start=1):
                if not isinstance(r, dict):
                    erros.append(f"{arq}: relacoes[{idx}] deve ser objeto")
                    continue
                rtipo = r.get("tipo")
                alvo = r.get("alvo")
                if rtipo not in RELACOES:
                    erros.append(
                        f"{arq}: relacoes[{idx}] tipo desconhecido {rtipo!r} "
                        f"(permitidos: {sorted(RELACOES)})"
                    )
                if not alvo or alvo not in conceitos:
                    erros.append(f"{arq}: relacoes[{idx}] aponta para alvo inexistente {alvo!r}")
                elif rtipo == "contradiz":
                    no_alvo = conceitos[alvo]
                    if status in ATIVOS and no_alvo.get("status") in ATIVOS:
                        n1, n2 = nivel_de_no(c), nivel_de_no(no_alvo)
                        if n1 is not None and n1 == n2:
                            erros.append(
                                f"{arq}: aresta 'contradiz' liga dois nós ativos do mesmo nível "
                                f"({ident} e {alvo}, nível {n1}); resolva por revogação ou registre como 'tensao'"
                            )

    if legado_sem_enunciado:
        avisos.append(
            f"{len(legado_sem_enunciado)} nó(s) legado sem 'enunciado' no frontmatter "
            f"(previsto para migração na Fase 3): {', '.join(sorted(legado_sem_enunciado))}"
        )

    # --- 4. Checar conceitos órfãos ---
    conceitos_referenciados: set[str] = set()
    for ident, c in conceitos.items():
        for cid in c.get("conceitos") or []:
            if isinstance(cid, str):
                conceitos_referenciados.add(cid)
        for r in c.get("relacoes") or []:
            if isinstance(r, dict) and isinstance(r.get("alvo"), str):
                conceitos_referenciados.add(r["alvo"])
    for ident, c in conceitos.items():
        if c.get("type") == "Conceito" and c.get("status") == "aceito":
            if ident not in conceitos_referenciados:
                avisos.append(f"{c['__arquivo__']}: Conceito {ident} não referenciado por nenhuma Proposicao ou Principio")

    # --- 5. DAG de dependências, ciclos, fechamento e propagação ---
    grafo: dict[str, list[str]] = {}
    for ident, c in conceitos.items():
        deps = [d for d in (c.get("depends_on") or []) if isinstance(d, str)]
        suportes = [s for s in (c.get("suporte") or []) if isinstance(s, str)]
        grafo[ident] = list(dict.fromkeys(deps + suportes))
        for d in deps:
            if d not in conceitos:
                erros.append(f"{c['__arquivo__']}: depende de {d!r}, que não existe")

    visitado: set[str] = set()
    pilha: list[str] = []

    def dfs(no: str):
        visitado.add(no)
        pilha.append(no)
        for d in grafo.get(no, []):
            if d in pilha:
                ciclo = " -> ".join(pilha[pilha.index(d):] + [d])
                erros.append(f"ciclo no DAG: {ciclo}")
            elif d not in visitado and d in grafo:
                dfs(d)
        pilha.pop()

    for no in grafo:
        if no not in visitado:
            dfs(no)

    def descendentes(ident: str) -> set[str]:
        filhos: dict[str, list[str]] = {}
        for n, deps in grafo.items():
            for d in deps:
                filhos.setdefault(d, []).append(n)
        vistos, fila = set(), list(filhos.get(ident, []))
        while fila:
            n = fila.pop()
            if n in vistos:
                continue
            vistos.add(n)
            fila.extend(filhos.get(n, []))
        return vistos

    for ident, c in conceitos.items():
        tipo, status = c.get("type"), c.get("status")
        if tipo == "Teorema" and status == "provado":
            for d in c.get("depends_on") or []:
                if d in conceitos and conceitos[d].get("status") not in ATIVOS:
                    erros.append(
                        f"{c['__arquivo__']}: provado, mas depende de {d} "
                        f"com status {conceitos[d].get('status')!r}"
                    )
        if status == "revogado":
            for d in sorted(descendentes(ident)):
                st_d = conceitos[d].get("status")
                if conceitos[d].get("type") == "Teorema" and st_d == "provado":
                    erros.append(
                        f"{conceitos[d]['__arquivo__']}: ainda 'provado', "
                        f"mas depende do nó revogado {ident}"
                    )

    # --- 6. Livro de prova (Teorema.proof) ---
    for ident, c in conceitos.items():
        if c.get("type") != "Teorema" or not c.get("proof"):
            continue
        arq = c["__arquivo__"]
        passos = c["proof"]
        citados: set[str] = set()
        for i, passo in enumerate(passos, start=1):
            if not isinstance(passo, dict):
                erros.append(f"{arq}: passo {i} inválido")
                continue
            regra = passo.get("regra")
            if regra not in REGRAS:
                erros.append(f"{arq}: passo {i}: regra desconhecida {regra!r}")
                continue
            if regra == "aplicacao_esquema" and not passo.get("esquema"):
                avisos.append(
                    f"{arq}: passo {i}: 'aplicacao_esquema' sem campo 'esquema' explícito"
                )
            de = passo.get("de") or []
            if not isinstance(de, list):
                erros.append(f"{arq}: passo {i}: 'de' deve ser lista")
                continue
            esperado = REGRAS[regra]
            if esperado is None:
                if len(de) < 2:
                    erros.append(f"{arq}: passo {i}: {regra} exige ao menos 2 antecedentes")
            elif len(de) != esperado:
                erros.append(
                    f"{arq}: passo {i}: {regra} exige {esperado} antecedente(s), veio {len(de)}"
                )
            for ref in de:
                if isinstance(ref, int):
                    if ref < 1 or ref >= i:
                        erros.append(f"{arq}: passo {i}: referência inválida ao passo {ref}")
                elif isinstance(ref, str):
                    if ref not in conceitos:
                        erros.append(f"{arq}: passo {i}: refere {ref!r}, que não existe")
                    else:
                        citados.add(ref)
                else:
                    erros.append(f"{arq}: passo {i}: antecedente inválido {ref!r}")
            if not passo.get("afirma"):
                erros.append(f"{arq}: passo {i}: falta 'afirma'")
        if passos and c.get("enunciado"):
            final = normalizar(passos[-1].get("afirma", ""))
            alvo = normalizar(c["enunciado"])
            if final != alvo:
                erros.append(
                    f"{arq}: conclusão da prova ({passos[-1].get('afirma')!r}) "
                    f"difere do enunciado ({c['enunciado']!r})"
                )
        declarados = set(c.get("depends_on") or [])
        if citados != declarados:
            faltam = sorted(citados - declarados)
            sobram = sorted(declarados - citados)
            if faltam:
                erros.append(f"{arq}: prova cita {faltam}, ausente(s) em depends_on")
            if sobram:
                erros.append(f"{arq}: depends_on declara {sobram}, não citado(s) na prova")

    # --- 7. Validar verificacoes/ (Camada 5 + trava anti-alucinação) ---
    for ident, v in verificacoes.items():
        arq = v["__arquivo__"]
        if v.get("type") != "Verificacao":
            erros.append(f"{arq}: esperado type 'Verificacao', veio {v.get('type')!r}")
        if not isinstance(ident, str) or not ID_RE.match(ident or ""):
            erros.append(f"{arq}: ID inválido {ident!r}")
        if not (v.get("titulo") or v.get("title")):
            erros.append(f"{arq}: falta 'titulo' (ou 'title')")
        for campo in ("data", "afirmacao_original", "veredito_geral", "confianca"):
            if not v.get(campo):
                erros.append(f"{arq}: campo obrigatório ausente: {campo}")
        if v.get("veredito_geral") and v["veredito_geral"] not in VEREDITOS:
            erros.append(f"{arq}: veredito_geral inválido {v['veredito_geral']!r}")
        if v.get("confianca") and v["confianca"] not in CONFIANCAS:
            erros.append(f"{arq}: confianca inválida {v['confianca']!r}")

        base_c = v.get("base_consultada")
        if not isinstance(base_c, list) or not base_c:
            erros.append(f"{arq}: base_consultada deve ser lista não vazia")
        elif obras:
            for ob in base_c:
                if ob not in obras:
                    erros.append(f"{arq}: base_consultada cita obra {ob!r} ausente em fontes/")

        cob = v.get("cobertura_completa")
        if not isinstance(cob, bool):
            erros.append(f"{arq}: cobertura_completa deve ser booleano (true/false)")
        elif not cob and not v.get("obras_faltantes_relevantes"):
            avisos.append(f"{arq}: cobertura_completa=false sem 'obras_faltantes_relevantes'")

        atoms = v.get("afirmacoes_atomicas")
        if not isinstance(atoms, list) or not atoms:
            erros.append(f"{arq}: afirmacoes_atomicas deve ser lista não vazia")
        else:
            for idx, a in enumerate(atoms, start=1):
                if not isinstance(a, dict):
                    erros.append(f"{arq}: afirmacoes_atomicas[{idx}] deve ser objeto")
                    continue
                for campo in ("id", "enunciado", "tipo", "veredito", "confianca"):
                    if not a.get(campo):
                        erros.append(f"{arq}: afirmacoes_atomicas[{idx}] falta {campo!r}")
                if a.get("tipo") and a["tipo"] not in TIPOS_AFIRMACAO:
                    erros.append(f"{arq}: afirmacoes_atomicas[{idx}] tipo inválido {a['tipo']!r}")
                if a.get("veredito") and a["veredito"] not in VEREDITOS:
                    erros.append(f"{arq}: afirmacoes_atomicas[{idx}] veredito inválido {a['veredito']!r}")
                if a.get("confianca") and a["confianca"] not in CONFIANCAS:
                    erros.append(f"{arq}: afirmacoes_atomicas[{idx}] confianca inválida {a['confianca']!r}")
                bcits = a.get("blocos_citados")
                if not isinstance(bcits, list):
                    erros.append(f"{arq}: afirmacoes_atomicas[{idx}] 'blocos_citados' deve ser lista")
                else:
                    for bid in bcits:
                        if bid not in blocos:
                            erros.append(
                                f"{arq}: afirmacoes_atomicas[{idx}] cita bloco_id inexistente na Camada 0: {bid!r}"
                            )
                for nid in a.get("nos_citados") or []:
                    if nid not in conceitos:
                        erros.append(
                            f"{arq}: afirmacoes_atomicas[{idx}] cita nó inexistente: {nid!r}"
                        )

        # Também confere menções de bloco_id no corpo do relatório
        for bid in sorted(set(BLOCO_CORPO_RE.findall(corpos_v.get(ident, "")))):
            if bid not in blocos:
                erros.append(f"{arq}: corpo cita bloco_id inexistente na Camada 0: {bid!r}")

    return {
        "blocos": blocos,
        "obras": sorted(obras),
        "conceitos": conceitos,
        "verificacoes": verificacoes,
        "erros": erros,
        "avisos": avisos,
    }


# ---------------------------------------------------------------------------
# Relatório, índice e DAG
# ---------------------------------------------------------------------------

def imprimir_relatorio(res: dict, estrito: bool = False):
    conceitos = res["conceitos"]
    verificacoes = res["verificacoes"]
    por_tipo: dict[str, int] = {}
    por_status: dict[str, int] = {}
    arestas_dep = 0
    arestas_sup = 0
    arestas_rel = 0
    for c in conceitos.values():
        t = c.get("type")
        s = c.get("status")
        por_tipo[t] = por_tipo.get(t, 0) + 1
        por_status[s] = por_status.get(s, 0) + 1
        arestas_dep += len(c.get("depends_on") or [])
        arestas_sup += len(c.get("suporte") or [])
        arestas_rel += len(c.get("relacoes") or [])

    print("EspiritAI — Relatório de verificação")
    print(f"Camada 0 (fontes): obras={res['obras']} | blocos={len(res['blocos'])}")
    print(
        f"Camadas 1–4 (conhecimento): {len(conceitos)} nós | "
        f"arestas: {arestas_dep + arestas_sup + arestas_rel} "
        f"(depends_on={arestas_dep}, suporte={arestas_sup}, relacoes={arestas_rel})"
    )
    print("  Por tipo:", dict(sorted(por_tipo.items())))
    print("  Por status:", dict(sorted(por_status.items())))
    print(f"Camada 5 (verificacoes): {len(verificacoes)} caso(s)")
    for a in res["avisos"]:
        print("AVISO:", a)
    for e in res["erros"]:
        print("ERRO:", e)
    falhou = bool(res["erros"]) or (estrito and bool(res["avisos"]))
    if not falhou:
        msg = "OK" if not res["avisos"] else f"OK ({len(res['avisos'])} aviso(s))"
        print(msg)
    else:
        print(f"FALHOU ({len(res['erros'])} erro(s), {len(res['avisos'])} aviso(s))")


def gerar_index(res: dict, raiz: Path = RAIZ):
    bundle = raiz / "conhecimento"
    conceitos = res["conceitos"]
    verificacoes = res["verificacoes"]
    linhas = [
        "# Índice do EspiritAI",
        "",
        "Gerado automaticamente por `python3 ferramentas/verificar.py --index`.",
        "",
    ]
    ordem = (
        ("Meta", "Meta-princípios"),
        ("Principio", "Princípios consolidados"),
        ("Conceito", "Conceitos (glossário)"),
        ("Proposicao", "Proposições"),
        ("Teorema", "Teoremas"),
        ("Axioma", "Axiomas"),
        ("Premissa", "Premissas"),
        ("Definicao", "Definições"),
    )
    for tipo, titulo in ordem:
        grupo = sorted(
            (c for c in conceitos.values() if c.get("type") == tipo),
            key=lambda c: c["id"],
        )
        if not grupo:
            continue
        linhas += [f"## {titulo}", "", "| ID | Enunciado | Status |", "|----|-----------|--------|"]
        for c in grupo:
            arq = c["__arquivo__"].relative_to(bundle).as_posix()
            texto = str(c.get("enunciado") or c.get("title") or "").replace("|", "\\|")
            linhas.append(f"| [{c['id']}]({arq}) | {texto} | {c.get('status')} |")
        linhas.append("")

    if verificacoes:
        linhas += [
            "## Casos de verificação (Camada 5)",
            "",
            "| ID | Afirmação / Título | Veredito | Cobertura |",
            "|----|--------------------|----------|-----------|",
        ]
        for ident, v in sorted(verificacoes.items()):
            arq = Path("..") / v["__arquivo__"].relative_to(raiz)
            titulo = str(v.get("titulo") or v.get("title") or "").replace("|", "\\|")
            cob = "completa" if v.get("cobertura_completa") else "parcial"
            linhas.append(f"| [{ident}]({arq.as_posix()}) | {titulo} | `{v.get('veredito_geral')}` | {cob} |")
        linhas.append("")

    (bundle / "index.md").write_text("\n".join(linhas), encoding="utf-8")
    print("conhecimento/index.md atualizado.")


def gerar_dag(res: dict):
    conceitos = res["conceitos"]
    print("```mermaid")
    print("graph TD")
    for ident, c in sorted(conceitos.items()):
        rotulo = str(c.get("title") or ident).replace('"', "'")
        print(f'  {ident}["{ident}: {rotulo}"]')
    for ident, c in sorted(conceitos.items()):
        for d in c.get("depends_on") or []:
            print(f"  {d} --> {ident}")
        for s in c.get("suporte") or []:
            print(f"  {s} -. suporte .-> {ident}")
        for r in c.get("relacoes") or []:
            if isinstance(r, dict) and r.get("alvo"):
                print(f"  {ident} -- {r.get('tipo')} --> {r.get('alvo')}")
    print("```")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--index", action="store_true", help="regenerar conhecimento/index.md")
    p.add_argument("--dag", action="store_true", help="imprimir o grafo em Mermaid")
    p.add_argument("--json", action="store_true", help="relatório em JSON")
    p.add_argument("--estrito", action="store_true", help="tratar avisos como erros")
    args = p.parse_args()

    res = verificar()
    falhou = bool(res["erros"]) or (args.estrito and bool(res["avisos"]))

    if args.json:
        print(json.dumps(
            {
                "obras": res["obras"],
                "blocos_camada0": len(res["blocos"]),
                "conceitos": len(res["conceitos"]),
                "verificacoes": len(res["verificacoes"]),
                "erros": res["erros"],
                "avisos": res["avisos"],
            },
            ensure_ascii=False, indent=2,
        ))
    else:
        imprimir_relatorio(res, estrito=args.estrito)

    if args.dag:
        gerar_dag(res)
    if args.index and not res["erros"]:
        gerar_index(res)
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main())
