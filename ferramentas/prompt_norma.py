#!/usr/bin/env python3
"""Monta a mensagem pronta para o ChatGPT gerar o resumo e as questões de uma norma, a partir de uma receita.

Uso, a partir da pasta do repositório:
  python ferramentas/prompt_norma.py                      lista as receitas disponíveis
  python ferramentas/prompt_norma.py res-02-2021 --abrir  parte 1 da receita ferramentas/receitas/res-02-2021.json
  python ferramentas/prompt_norma.py res-02-2021 2        parte 2 (quando a receita tiver mais de uma)

A receita (ferramentas/receitas/<id>.json) traz o título da página, as notas de vigência e, para cada parte,
o título, o número de questões, a distribuição por artigo e os pontos que exigem exatidão. O texto da norma vem
de ferramentas/textos/<fonte>.txt. A ferramenta grava:
  rascunhos/prompt-<id>-p<N>.txt   mensagem de geração (cole numa conversa nova do ChatGPT)
  rascunhos/prompt-revisao.txt     mensagem de autorrevisão (cole logo depois da resposta)
  rascunhos/<id>-notas.txt         notas de vigência do topo da página (só antes da primeira montagem)
e imprime os comandos de validação, montagem, teste e publicação.
"""
import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent
REPO = PASTA.parent
TEXTOS = PASTA / "textos"
RECEITAS = PASTA / "receitas"
RASCUNHOS = REPO / "rascunhos"
REGISTRO = REPO / "dados" / "normas.json"
ARTIGO = re.compile(r"^Art\.\s?(\d+)")
SITE = "https://luiz-hp.github.io/alepa-cargo15/"

GERACAO = """Você vai produzir material de estudo para o concurso da ALEPA 2026 (banca Fundação CETAP), cargo Analista Legislativo – Assistência Legislativa, usando EXCLUSIVAMENTE o texto colado no final desta mensagem: {norma}. Não use nenhuma outra lei nem conhecimento externo.

IMPORTANTE: responda SOMENTE com o bloco de código JSON descrito abaixo. Não escreva nada antes ou depois do JSON.

TAREFA: gerar uma parte intitulada "{titulo}", que abrange {artigos_min}, com {n} questões.
{obs}
DISTRIBUIÇÃO OBRIGATÓRIA DAS {n} QUESTÕES
{distribuicao}

PONTOS QUE EXIGEM EXATIDÃO (confira cada um no texto antes de usar)
{pontos}

TIPOS DE QUESTÃO
- Pelo menos {neg} questões no formato "assinale a alternativa INCORRETA".{caso_linha}
- Estilo de banca: troca de órgãos, de números e prazos, de marcos (publicação x efeitos), de critérios, de qualificativos (somente x preferencialmente; poderá x deverá) e de itens de listas fechadas.

REGRAS DAS QUESTÕES
1. 5 alternativas (A a E), apenas uma correta, todas de tamanho parecido e plausíveis. Não use "todas as anteriores", "nenhuma das anteriores", "apenas I e II" nem itens em algarismos romanos: o site embaralha as alternativas. Não use distratores absurdos.
2. Cada pegadinha só pode ser o erro de UMA questão, e uma questão não pode entregar a resposta de outra.
3. Nas questões INCORRETA, as quatro alternativas verdadeiras devem afirmar quatro coisas diferentes, e nenhuma delas pode contradizer diretamente a alternativa errada (isso entrega o gabarito por eliminação).
4. Nenhuma alternativa pode ser verdadeira por obviedade nem conter expressão vaga ou sem sentido jurídico. A alternativa errada nasce de uma troca pontual e plausível, e não de uma frase artificial que nenhuma banca escreveria.
5. Nas questões que pedem a alternativa correta, as quatro erradas precisam estar erradas de verdade: acrescentar a uma regra uma autorização ou ressalva que o texto não prevê não a torna falsa se a conduta continuar proibida (ou permitida).
6. Não use, numa alternativa, uma palavra que o texto reserva para outro conceito.
7. Comentário: uma linha por alternativa, na ordem, começando com "A) CORRETA." ou "A) INCORRETA." (nas questões INCORRETA, use "A) CORRETA (opção verdadeira)." e "A) INCORRETA (gabarito)."), com o motivo e o dispositivo. Nunca cite outra letra dentro do comentário. Não afirme nada que o texto não diga.
8. base_legal: dispositivo e trecho LITERAL completo, copiado do texto sem alterar nenhuma palavra, nenhum sinal e nenhuma pontuação (inclusive erros de grafia, acentuação e maiúsculas do original), sem reticências e sem rótulos colados antes do texto (escreva "Parágrafo único. Texto...", e não "Art. 1º, parágrafo único. Texto..."; o artigo vai no campo "dispositivo"). Cada dispositivo fica numa única linha: não reproduza as quebras de linha do texto colado. Ao citar inciso ou parágrafo, inclua também a linha do caput do artigo. A base_legal deve sustentar TODAS as alternativas.
9. Ementa, preâmbulo, assinaturas, dados de publicação e linhas iniciadas por asterisco não são texto normativo: não os use como base_legal nem faça questões sobre eles.
10. Quando o texto remeter a outra norma, não faça perguntas sobre o conteúdo dessa outra norma.
11. Os enunciados citam "{citacao}". Gabaritos distribuídos entre A e E, sem passar de 30% na mesma letra.
12. Escreva tudo em português, sem notas internas e sem marcadores de citação como [1]. Não numere os enunciados.

RESUMO
- No máximo {palavras} palavras, em blocos curtos, com **negrito** nos números, órgãos, prazos e palavras-chave. Não use itálico nem asterisco simples: o site só entende **negrito**.
- Tipos de bloco permitidos: "texto", "lista" (com "itens"), "tabela" e "atencao".
- Tabelas com 2 colunas (no máximo 3) e células curtas, porque o site é lido no celular; na primeira coluna, palavras de até 12 letras.
- 1 bloco "atencao" com as 3 pegadinhas mais prováveis.

FORMATO DE SAÍDA
Responda SOMENTE com um bloco de código JSON válido. Aspas duplas dentro de textos devem ser escapadas (\\"). Estrutura:

{{
  "titulo": "{titulo}",
  "artigos": "{artigos}",
  "resumo": [
    {{ "tipo": "texto", "conteudo": "Parágrafo do resumo." }},
    {{ "tipo": "lista", "itens": ["item", "item"] }},
    {{ "tipo": "tabela", "colunas": ["Tema", "Regra"], "linhas": [["texto", "texto"]] }},
    {{ "tipo": "atencao", "conteudo": "Pegadinhas mais prováveis." }}
  ],
  "questoes": [
    {{
      "enunciado": "De acordo com {citacao}, ...",
      "alternativas": {{ "A": "texto", "B": "texto", "C": "texto", "D": "texto", "E": "texto" }},
      "gabarito": "C",
      "comentario": "A) INCORRETA. Motivo.\\nB) INCORRETA. Motivo.\\nC) CORRETA. Motivo.\\nD) INCORRETA. Motivo.\\nE) INCORRETA. Motivo.",
      "base_legal": {{ "dispositivo": "Art. 1º, parágrafo único", "texto": "Art. 1º Linha do caput, literal.\\nParágrafo único. Linha do parágrafo, literal." }}
    }}
  ]
}}

Antes de responder, confira: são {n} questões; a distribuição segue a lista acima; há pelo menos {neg} questões INCORRETA{caso}; os gabaritos estão espalhados; cada gabarito confere com a base_legal; não há reticências; o JSON é válido.

TEXTO DA NORMA:

{texto}
"""

REVISAO = """Revise o JSON que você acabou de gerar, comparando-o com o texto da norma colado na mensagem anterior. Não crie questões novas: corrija somente o que violar as regras abaixo e responda apenas com o JSON completo corrigido, sem nenhum texto fora do bloco.

1. Cada base_legal deve ser cópia literal do texto (palavras, sinais, pontuação e erros de grafia do original), sem reticências e sem rótulos colados antes do texto. Cada linha começa no início de um dispositivo (Art., §, Parágrafo único, inciso ou alínea) e fica numa única linha; ao citar inciso ou parágrafo, inclua a linha do caput.
2. A base_legal deve sustentar TODAS as alternativas; se alguma depender de outro dispositivo, acrescente-o, também literal. Se depender de outra norma, troque a alternativa.
3. Confira, em cada questão, números, prazos, órgãos, autoridades e listas contra o texto.
4. Nas questões "INCORRETA", as quatro alternativas verdadeiras devem afirmar quatro coisas diferentes, e nenhuma pode contradizer diretamente a alternativa errada.
5. Nas questões que pedem a alternativa correta, confirme que cada alternativa errada é realmente falsa segundo o texto.
6. Cada pegadinha só pode ser o erro de UMA questão, e uma questão não pode entregar a resposta de outra.
7. Nenhuma alternativa pode ser artificial, absurda ou vaga. Se a alternativa correta for bem mais longa que as outras, equilibre os tamanhos.
8. Comentário: 5 linhas, de A a E, iniciadas por "X) CORRETA." ou "X) INCORRETA." (nas questões INCORRETA: "X) CORRETA (opção verdadeira)." e "X) INCORRETA (gabarito)."), indicando o dispositivo, sem citar outras letras e sem afirmar nada que o texto não diga.
9. Gabaritos distribuídos entre A e E, sem passar de 30% na mesma letra.
10. No resumo, só **negrito** (sem itálico nem asterisco simples) e tabelas de no máximo 3 colunas.
"""


def nome_norma(meta):
    if meta["tipo"] == "Constituição Estadual":
        return "Constituição do Estado do Pará"
    return f"{meta['tipo']} nº {meta['numero']}/{meta['ano']}"


def sem_redacao_anterior(linhas):
    """Tira os blocos "* A redação anterior continha o seguinte teor:" e o texto revogado que vem logo abaixo."""
    saida, pulando = [], False
    for l in linhas:
        if re.match(r"^\*.*reda[çc][ãa]o (anterior|original)", l, re.I):
            pulando = True
            continue
        if pulando:
            if l.strip():
                continue
            pulando = False
        saida.append(l)
    return saida


def aplica_registro(rec):
    """Ajusta campos do registro (ementa, observação) indicados na receita, se ainda estiverem diferentes."""
    ajustes = rec.get("registro") or {}
    if not ajustes:
        return []
    reg = json.loads(REGISTRO.read_text(encoding="utf-8"))
    feitos = []
    for n in reg["normas"]:
        for campo, valor in ajustes.get(n["id"], {}).items():
            if n.get(campo) != valor:
                n[campo] = valor
                feitos.append(f"{n['id']}.{campo}")
    if feitos:
        REGISTRO.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return feitos


def le_texto(fonte, trecho=None, corte=None):
    caminho = TEXTOS / f"{fonte}.txt"
    linhas = [re.sub(r"[ \t]{2,}", " ", l.strip()) for l in caminho.read_text(encoding="utf-8").splitlines()]
    linhas = [l for l in linhas if not re.fullmatch(r"_{5,}", l.strip())]
    linhas = sem_redacao_anterior(linhas)
    if corte:  # corta o texto a partir da primeira linha que começa com o marcador (ex.: "ANEXO I")
        fim = next((i for i, l in enumerate(linhas) if l.startswith(corte)), len(linhas))
        linhas = linhas[:fim]
    if trecho:
        a, b = trecho
        inicios = {}
        for i, l in enumerate(linhas):
            m = ARTIGO.match(l.strip())
            if m:
                inicios.setdefault(int(m.group(1)), i)
        ini = inicios[a]
        # inclui os títulos de capítulo e seção logo acima do primeiro artigo
        while ini > 0 and not ARTIGO.match(linhas[ini - 1]) and not linhas[ini - 1].endswith((".", ";", ":")):
            ini -= 1
        proximos = [i for n, i in inicios.items() if n > b]
        fim = min(proximos) if proximos else len(linhas)
        # e deixa os títulos do trecho seguinte de fora
        while proximos and fim > ini and not linhas[fim - 1].endswith((".", ";", ":", "”", '"')):
            fim -= 1
        linhas = linhas[ini:fim]
    return "\n".join(linhas).strip()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("id", nargs="?")
    ap.add_argument("parte", nargs="?", type=int, default=1)
    ap.add_argument("--abrir", action="store_true")
    a = ap.parse_args()

    if not a.id:
        print("Receitas disponíveis:")
        for r in sorted(RECEITAS.glob("*.json")):
            rec = json.loads(r.read_text(encoding="utf-8"))
            print(f"  {r.stem:<14} {len(rec['partes'])} parte(s)  {rec['titulo_pagina']}")
        print("\nUso: python ferramentas/prompt_norma.py <id> [parte] --abrir")
        return 0

    rec = json.loads((RECEITAS / f"{a.id}.json").read_text(encoding="utf-8"))
    if not 1 <= a.parte <= len(rec["partes"]):
        print(f"ERRO: a receita tem {len(rec['partes'])} parte(s).")
        return 1
    parte = rec["partes"][a.parte - 1]
    reg = {n["id"]: n for n in json.loads(REGISTRO.read_text(encoding="utf-8"))["normas"]}
    norma = nome_norma(reg[a.id])
    fontes = rec.get("fontes") or [a.id]
    ids = rec.get("ids", [])

    blocos = []
    lista = parte.get("fontes", fontes)
    for item in lista:
        f = item["fonte"] if isinstance(item, dict) else item
        trecho = item.get("trecho") if isinstance(item, dict) else parte.get("trecho")
        corte = item.get("corte") if isinstance(item, dict) else parte.get("corte")
        cabeca = f"[{nome_norma(reg[f])}]\n" if len(lista) > 1 and f in reg else ""
        blocos.append(cabeca + le_texto(f, trecho, corte))
    for feito in aplica_registro(rec):
        print(f"Registro ajustado: {feito}")
    reg = {n["id"]: n for n in json.loads(REGISTRO.read_text(encoding="utf-8"))["normas"]}
    norma = parte.get("norma", norma)
    citacao = parte.get("citacao", f"a {norma}")
    caso = parte.get("caso_pratico", True)
    n = parte["questoes"]
    artigos = parte["artigos"]
    msg = GERACAO.format(
        norma=norma, citacao=citacao, titulo=parte["titulo"], artigos=artigos, artigos_min=artigos[0].lower() + artigos[1:], n=n,
        neg=math.ceil(0.35 * n), palavras=parte.get("palavras_resumo", 250),
        caso=" e 1 caso prático" if caso else "",
        caso_linha="\n- Inclua 1 caso prático (uma situação concreta resolvida pelo texto)." if caso else "",
        obs=(parte["observacoes"] + "\n") if parte.get("observacoes") else "",
        distribuicao="\n".join(f"- {d}" for d in parte["distribuicao"]),
        pontos="\n".join(f"- {p}" for p in parte["pontos"]),
        texto="\n\n".join(blocos))

    RASCUNHOS.mkdir(exist_ok=True)
    destino = RASCUNHOS / f"prompt-{a.id}-p{a.parte}.txt"
    destino.write_text(msg, encoding="utf-8")
    (RASCUNHOS / "prompt-revisao.txt").write_text(REVISAO, encoding="utf-8")

    arquivo = rec.get("arquivo", a.id)
    material = REPO / "dados" / "normas" / f"{arquivo}.json"
    primeira = not material.exists()
    notas = RASCUNHOS / f"{a.id}-notas.txt"
    # receita que entra numa página que já existe (ex.: Res. 13/1991 na página do DL 02/2017)
    entra = not primeira and arquivo != a.id and a.parte == 1
    if (primeira or entra) and rec.get("notas"):
        notas.write_text("\n".join(rec["notas"]) + "\n", encoding="utf-8")

    rasc = f"rascunhos/{a.id}-p{a.parte}.json"
    fts = " ".join(fontes)
    print(f"Mensagem do ChatGPT: {destino.relative_to(REPO)} ({len(msg)} caracteres)")
    print("Autorrevisão:        rascunhos/prompt-revisao.txt")
    print(f"\nSalve a resposta final do ChatGPT em {rasc} e rode:")
    print(f"  python ferramentas/valida_norma.py {rasc} {fts}")
    if primeira:
        extra = f' --titulo "{rec["titulo_pagina"]}"'
        if rec.get("notas"):
            extra += f" --notas rascunhos/{a.id}-notas.txt"
        if ids:
            extra += " --ids " + " ".join(ids)
        if arquivo != a.id:
            extra += f" --arquivo {arquivo}"
        print(f"  python ferramentas/monta_material.py {a.id} {rasc}{extra} --fontes {fts}")
    else:
        extra = f" --arquivo {arquivo}" if arquivo != a.id else ""
        if entra:
            if rec.get("titulo_pagina"):
                extra += f' --titulo "{rec["titulo_pagina"]}"'
            if rec.get("notas"):
                extra += f" --notas rascunhos/{a.id}-notas.txt"
            if ids:
                extra += " --ids " + " ".join(ids)
        print(f"  python ferramentas/monta_material.py {a.id} {rasc} --acrescentar{extra} --fontes {fts}")
    print(f"  python ferramentas/testa_norma.py {a.id}")
    print("  git add dados ferramentas")
    print(f'  git commit -m "{norma}: {parte["titulo"]}"')
    print("  git push")
    print(f"  python ferramentas/testa_norma.py {a.id} --site {SITE}")
    if a.abrir and hasattr(os, "startfile"):
        os.startfile(destino)
    return 0


if __name__ == "__main__":
    sys.exit(main())
