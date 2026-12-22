#!/usr/bin/env python3
"""Verificador do bundle de conhecimento (formato OKF + DAG de provas).

Cada conceito é um arquivo markdown com frontmatter YAML. O verificador:
  * valida campos obrigatórios, tipos e status permitidos;
  * constrói o DAG de dependências e detecta ciclos;
  * confere que teoremas "provados" só dependem de axiomas/premissas
    aceitos ou de teoremas provados;
  * confere o livro de prova: regras conhecidas, referências existentes,
    passos citados anteriores ao passo atual e conclusão igual ao enunciado;
  * propaga revisão: se um axioma é revogado, descendentes não podem
    continuar "provados".

Uso:
    python3 ferramentas/verificar.py [--index] [--dag] [--json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
BUNDLE = RAIZ / "conhecimento"
EXCLUIR = {"index.md", "log.md", "regras.md"}

TIPOS = {"Axioma", "Premissa", "Definicao", "Teorema", "Meta"}
STATUS = {
    "Axioma": {"aceito", "revogado"},
    "Premissa": {"aceito", "refutado"},
    "Definicao": {"aceito"},
    "Teorema": {"provado", "conjectura", "refutado", "a_reverificar", "obsoleto"},
    "Meta": {"aceito", "conjectura", "a_reverificar"},
}
OBRIGATORIOS = ("type", "id", "title", "status", "scope")
PROVADOS = {"provado"}

# regras de inferência: número de antecedentes; None = variável (>= 2)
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


def normalizar(texto: str) -> str:
    texto = str(texto).strip().lower()
    texto = re.sub(r"\s+", " ", texto)
    return texto.rstrip(".")


def ler_conceitos():
    conceitos = {}
    duplicados = []
    for caminho in sorted(BUNDLE.rglob("*.md")):
        if caminho.relative_to(BUNDLE).as_posix() in EXCLUIR:
            continue
        if caminho.name in EXCLUIR:
            continue
        texto = caminho.read_text(encoding="utf-8")
        if not texto.startswith("---"):
            conceitos.setdefault("__sem_frontmatter__", []).append(caminho)
            continue
        partes = texto.split("---", 2)
        if len(partes) < 3:
            conceitos.setdefault("__frontmatter_invalido__", []).append(caminho)
            continue
        dados = yaml.safe_load(partes[1]) or {}
        dados["__arquivo__"] = caminho
        ident = dados.get("id")
        if ident in conceitos:
            duplicados.append((ident, conceitos[ident]["__arquivo__"], caminho))
        else:
            conceitos[ident] = dados
    return conceitos, duplicados


def verificar():
    erros, avisos = [], []
    conceitos, duplicados = ler_conceitos()

    for chave in ("__sem_frontmatter__", "__frontmatter_invalido__"):
        for caminho in conceitos.pop(chave, []):
            erros.append(f"{caminho}: frontmatter YAML ausente ou inválido")

    for ident, a, b in duplicados:
        erros.append(f"ID duplicado {ident!r}: {a} e {b}")

    for ident, c in conceitos.items():
        arq = c["__arquivo__"]
        for campo in OBRIGATORIOS:
            if campo not in c or c[campo] in (None, ""):
                erros.append(f"{arq}: campo obrigatório ausente: {campo}")

        if not isinstance(ident, str) or not ID_RE.match(ident or ""):
            erros.append(f"{arq}: ID inválido {ident!r} (use A-Z, 0-9, _ e -)")

        tipo = c.get("type")
        if tipo not in TIPOS:
            erros.append(f"{arq}: tipo desconhecido {tipo!r} (permitidos: {sorted(TIPOS)})")
            continue

        status = c.get("status")
        if status not in STATUS[tipo]:
            erros.append(
                f"{arq}: status {status!r} não permitido para {tipo} "
                f"(permitidos: {sorted(STATUS[tipo])})"
            )

        deps = c.get("depends_on") or []
        if not isinstance(deps, list):
            erros.append(f"{arq}: depends_on deve ser lista")

        if tipo == "Teorema":
            if not c.get("enunciado"):
                erros.append(f"{arq}: teorema exige 'enunciado'")
            if status == "provado" and not c.get("proof"):
                erros.append(f"{arq}: teorema provado exige 'proof' (livro de prova)")

    # dependências existentes e ciclos
    grafo = {}
    for ident, c in conceitos.items():
        deps = c.get("depends_on") or []
        grafo[ident] = list(deps)
        for d in deps:
            if d not in conceitos:
                erros.append(f"{c['__arquivo__']}: depende de {d!r}, que não existe")

    visitado, pilha = set(), []

    def dfs(no):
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

    # fechamento e propagação de revisão
    def status_de(ident):
        return conceitos[ident].get("status")

    def descendentes(ident):
        filhos = {}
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
                if d in conceitos and status_de(d) not in {"aceito", "provado"}:
                    erros.append(
                        f"{c['__arquivo__']}: provado, mas depende de {d} "
                        f"com status {status_de(d)!r}"
                    )
        if tipo == "Axioma" and status == "revogado":
            for d in sorted(descendentes(ident)):
                if status_de(d) in PROVADOS:
                    erros.append(
                        f"{conceitos[d]['__arquivo__']}: ainda 'provado', "
                        f"mas depende do axioma revogado {ident}"
                    )

    # livro de prova
    for ident, c in conceitos.items():
        if c.get("type") != "Teorema" or not c.get("proof"):
            continue
        arq = c["__arquivo__"]
        passos = c["proof"]
        citados = set()
        for i, passo in enumerate(passos, start=1):
            if not isinstance(passo, dict):
                erros.append(f"{arq}: passo {i} inválido")
                continue
            regra = passo.get("regra")
            if regra not in REGRAS:
                erros.append(f"{arq}: passo {i}: regra desconhecida {regra!r}")
                continue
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

    return conceitos, erros, avisos


def imprimir_relatorio(conceitos, erros, avisos):
    por_tipo, por_status = {}, {}
    for c in conceitos.values():
        por_tipo[c.get("type")] = por_tipo.get(c.get("type"), 0) + 1
        por_status[c.get("status")] = por_status.get(c.get("status"), 0) + 1
    arestas = sum(len(c.get("depends_on") or []) for c in conceitos.values())

    print("Bundle:", BUNDLE)
    print("Conceitos:", len(conceitos), "| Arestas:", arestas)
    print("Por tipo:", dict(sorted(por_tipo.items())))
    print("Por status:", dict(sorted(por_status.items())))
    for a in avisos:
        print("AVISO:", a)
    for e in erros:
        print("ERRO:", e)
    print("OK" if not erros else f"FALHOU ({len(erros)} erro(s))")


def gerar_index():
    conceitos, _, _ = verificar()
    linhas = ["# Índice do bundle", "", "Gerado por `ferramentas/verificar.py --index`.", ""]
    for tipo in ("Axioma", "Premissa", "Definicao", "Teorema", "Meta"):
        grupo = sorted(
            (c for c in conceitos.values() if c.get("type") == tipo),
            key=lambda c: c["id"],
        )
        if not grupo:
            continue
        titulo = {"Definicao": "Definições", "Meta": "Meta"}.get(tipo, tipo + "s")
        linhas += [f"## {titulo}", "", "| ID | Enunciado | Status |", "|----|-----------|--------|"]
        for c in grupo:
            arq = c["__arquivo__"].relative_to(BUNDLE).as_posix()
            texto = c.get("enunciado") or c.get("title") or ""
            texto = str(texto).replace("|", "\\|")
            linhas.append(f"| [{c['id']}](/{arq}) | {texto} | {c.get('status')} |")
        linhas.append("")
    (BUNDLE / "index.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("index.md atualizado.")


def gerar_dag():
    conceitos, _, _ = verificar()
    print("```mermaid")
    print("graph TD")
    for ident, c in sorted(conceitos.items()):
        rotulo = str(c.get("title") or ident).replace('"', "'")
        print(f'  {ident}["{ident}: {rotulo}"]')
    for ident, c in sorted(conceitos.items()):
        for d in c.get("depends_on") or []:
            print(f"  {d} --> {ident}")
    print("```")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--index", action="store_true", help="regenerar conhecimento/index.md")
    p.add_argument("--dag", action="store_true", help="imprimir o DAG em Mermaid")
    p.add_argument("--json", action="store_true", help="relatório em JSON")
    args = p.parse_args()

    conceitos, erros, avisos = verificar()
    if args.json:
        print(json.dumps(
            {"conceitos": len(conceitos), "erros": erros, "avisos": avisos},
            ensure_ascii=False, indent=2,
        ))
    else:
        imprimir_relatorio(conceitos, erros, avisos)
    if args.dag:
        gerar_dag()
    if args.index and not erros:
        gerar_index()
    return 0 if not erros else 1


if __name__ == "__main__":
    sys.exit(main())
