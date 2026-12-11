"""Gera o site estático do benchmark em ``docs/site/``.

Lê ``results/results.json`` (a corrida atual, escrita pelo runner)
e ``results/historico.json`` (a lista de corridas anteriores, se
existir), acrescenta a corrida atual ao histórico e gera:

- ``docs/site/index.html`` — última corrida, tabelas por tipo de
  documento, gráficos em SVG inline (acurácia média por parser,
  tempo mediano por parser, e acurácia média por parser ao longo
  do histórico)
- ``docs/site/style.css`` — estilos do site (sem dependências)

O site é autocontido: não precisa de servidor nem de CDN — basta
abrir ``docs/site/index.html`` no navegador, ou publicá-lo como
GitHub Pages a partir de ``docs/``. Os gráficos são SVG gerados
aqui, sem JavaScript e sem bibliotecas externas.

Histórico: cada entrada de ``results/historico.json`` é um resumo
de uma corrida — data, número de resultados e, por parser,
acurácia média, tempo mediano, nº de leituras OK e nº total. Os
resultados completos de cada corrida continuam em
``results/results.json`` (só a corrida atual); o histórico guarda
resumos para o gráfico de linha não crescer sem limite. Se o
ficheiro não existir, é criado com a corrida atual — nunca são
inventados dados de corridas passadas: com uma só corrida, o
gráfico mostra um ponto e avisa que o histórico cresce a cada
corrida.

Uso: ``python scripts/gerar_site.py`` (depois de correr o runner).
"""

import html
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median

RESULTS_FILE = Path("results/results.json")
HISTORICO_FILE = Path("results/historico.json")
SITE_DIR = Path("docs/site")

# Cores do gráfico de linha (um por parser, por ordem de aparição).
CORES = ["#0066cc", "#cc6600", "#00994d", "#9933cc", "#cc3366", "#666666"]


def _agregar_por_parser(resultados):
    """Agrupa os resultados por parser: acurácia média, tempo mediano."""
    por_parser = {}
    for r in resultados:
        por_parser.setdefault(r["parser"], []).append(r)
    agregado = {}
    for parser, rs in por_parser.items():
        ok = [x for x in rs if x.get("ok")]
        agregado[parser] = {
            "total": len(rs),
            "ok": len(ok),
            "acuracia_media": mean([x["accuracy"] for x in rs]) if rs else 0.0,
            "tempo_mediano_ms": median([x["elapsed_ms"] for x in rs]) if rs else 0.0,
        }
    return agregado


def _svg_barras(itens, maximo, unidade, cor="#0066cc"):
    """Gráfico de barras horizontais em SVG.

    ``itens`` é uma lista de (rótulo, valor) já ordenada; ``maximo``
    é o valor que corresponde a 100% da largura da barra.
    """
    largura_rotulo = 200
    largura_barra = 320
    altura_barra = 22
    espaco = 10
    altura = len(itens) * (altura_barra + espaco) + espaco
    linhas = [
        f'<svg width="560" height="{altura}" role="img" '
        f'aria-label="Gráfico de barras">'
    ]
    y = espaco
    for rotulo, valor in itens:
        frac = (valor / maximo) if maximo else 0.0
        largura = max(2, round(frac * largura_barra))
        linhas.append(
            f'<text x="0" y="{y + 15}" font-size="13">{html.escape(str(rotulo))}</text>'
        )
        linhas.append(
            f'<rect x="{largura_rotulo}" y="{y}" width="{largura}" '
            f'height="{altura_barra}" fill="{cor}" />'
        )
        linhas.append(
            f'<text x="{largura_rotulo + largura + 8}" y="{y + 15}" '
            f'font-size="13">{html.escape(unidade(valor))}</text>'
        )
        y += altura_barra + espaco
    linhas.append("</svg>")
    return "\n".join(linhas)


def _svg_linha(historico, parsers):
    """Gráfico de linha: acurácia média por parser ao longo do histórico.

    ``historico`` é a lista de entradas (cada uma com "data" e
    "por_parser"); ``parsers`` é a lista de nomes de parsers a
    desenhar. Com uma só corrida, desenha os pontos sem linha.
    """
    largura, altura = 640, 280
    margem_x, margem_y = 50, 20
    n = len(historico)
    linhas = [
        f'<svg width="{largura}" height="{altura}" role="img" '
        f'aria-label="Acurácia média por parser ao longo das corridas">',
        # Eixos e grelha (0%, 50%, 100%).
        f'<line x1="{margem_x}" y1="{altura - margem_y}" '
        f'x2="{largura - 10}" y2="{altura - margem_y}" stroke="#999" />',
        f'<line x1="{margem_x}" y1="{margem_y}" x2="{margem_x}" '
        f'y2="{altura - margem_y}" stroke="#999" />',
    ]
    for pct in (0, 50, 100):
        y = (altura - margem_y) - (pct / 100) * (altura - 2 * margem_y)
        linhas.append(
            f'<line x1="{margem_x}" y1="{y:.0f}" x2="{largura - 10}" '
            f'y2="{y:.0f}" stroke="#eee" />'
        )
        linhas.append(
            f'<text x="8" y="{y + 4:.0f}" font-size="12">{pct}%</text>'
        )

    def _x(i):
        if n <= 1:
            return margem_x + (largura - margem_x - 10) / 2
        return margem_x + i * (largura - margem_x - 10) / (n - 1)

    def _y(acuracia):
        return (altura - margem_y) - acuracia * (altura - 2 * margem_y)

    for idx, parser in enumerate(parsers):
        cor = CORES[idx % len(CORES)]
        pontos = []
        for i, entrada in enumerate(historico):
            dados = entrada.get("por_parser", {}).get(parser)
            if dados is None:
                continue
            pontos.append((_x(i), _y(dados["acuracia_media"])))
        if len(pontos) >= 2:
            coords = " ".join(f"{x:.0f},{y:.0f}" for x, y in pontos)
            linhas.append(
                f'<polyline points="{coords}" fill="none" stroke="{cor}" '
                f'stroke-width="2" />'
            )
        for x, y in pontos:
            linhas.append(
                f'<circle cx="{x:.0f}" cy="{y:.0f}" r="4" fill="{cor}" />'
            )
        linhas.append(
            f'<text x="{largura - 10}" y="{margem_y + idx * 18}" '
            f'font-size="12" text-anchor="end" fill="{cor}">'
            f'{html.escape(parser)}</text>'
        )

    for i, entrada in enumerate(historico):
        data = str(entrada.get("data", ""))[:10]
        linhas.append(
            f'<text x="{_x(i):.0f}" y="{altura - 4}" font-size="11" '
            f'text-anchor="middle">{html.escape(data)}</text>'
        )
    linhas.append("</svg>")
    return "\n".join(linhas)


def _tabela_resultados(resultados):
    """Tabela HTML com os resultados de um grupo (um tipo de documento)."""
    linhas = [
        "<table>",
        "<tr><th>Parser</th><th>Amostra</th><th>Status</th>"
        "<th>Tipo</th><th>Acurácia</th><th>Tempo (ms)</th>"
        "<th>Erros</th></tr>",
    ]
    for r in resultados:
        status_classe = "ok" if r.get("ok") else "error"
        status_texto = "✅ OK" if r.get("ok") else "❌ Erro"
        tipo = r.get("documento_tipo") or "—"
        tipo_ok = r.get("tipo_ok")
        if tipo_ok is False:
            tipo += " ⚠️"
        erro = r.get("error") or "-"
        linhas.append(
            "<tr>"
            f"<td>{html.escape(str(r['parser']))}</td>"
            f"<td>{html.escape(str(r['sample']))}</td>"
            f'<td class="{status_classe}">{status_texto}</td>'
            f"<td>{html.escape(str(tipo))}</td>"
            f"<td>{r['accuracy'] * 100:.1f}%</td>"
            f"<td>{r['elapsed_ms']:.2f}</td>"
            f"<td>{html.escape(str(erro))}</td>"
            "</tr>"
        )
    linhas.append("</table>")
    return "\n".join(linhas)


def gerar_site():
    if not RESULTS_FILE.exists():
        print("⚠️ Ficheiro results/results.json não encontrado. Corre o runner primeiro!")
        return

    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        resultados = json.load(f)

    if not resultados:
        print("⚠️ results/results.json está vazio — nada para publicar.")
        return

    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    por_parser = _agregar_por_parser(resultados)

    # --- Histórico: lê, acrescenta a corrida atual, grava. --------
    historico = []
    if HISTORICO_FILE.exists():
        with open(HISTORICO_FILE, "r", encoding="utf-8") as f:
            historico = json.load(f)
    historico.append({
        "data": agora,
        "n_resultados": len(resultados),
        "amostras": sorted({r["sample"] for r in resultados}),
        "por_parser": por_parser,
    })
    HISTORICO_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(HISTORICO_FILE, "w", encoding="utf-8") as f:
        json.dump(historico, f, ensure_ascii=False, indent=2)

    # --- Gráficos da corrida atual. --------------------------------
    acuracia_itens = sorted(
        ((p, d["acuracia_media"]) for p, d in por_parser.items()),
        key=lambda x: -x[1],
    )
    tempo_itens = sorted(
        ((p, d["tempo_mediano_ms"]) for p, d in por_parser.items()),
        key=lambda x: x[1],
    )
    max_tempo = max([v for _, v in tempo_itens], default=0.0)

    grafico_acuracia = _svg_barras(
        acuracia_itens, 1.0, lambda v: f"{v * 100:.1f}%"
    )
    grafico_tempo = _svg_barras(
        tempo_itens, max_tempo, lambda v: f"{v:.2f} ms", cor="#cc6600"
    )
    parsers_hist = []
    for entrada in historico:
        for p in entrada.get("por_parser", {}):
            if p not in parsers_hist:
                parsers_hist.append(p)
    grafico_linha = _svg_linha(historico, parsers_hist)

    # --- Tabelas por tipo de documento. -----------------------------
    por_tipo = {}
    for r in resultados:
        por_tipo.setdefault(r.get("documento_tipo") or "sem tipo", []).append(r)
    seccoes_tipo = []
    for tipo in sorted(por_tipo):
        rs = sorted(por_tipo[tipo], key=lambda x: (x["parser"], x["sample"]))
        seccoes_tipo.append(f"<h2>{html.escape(tipo)}</h2>")
        seccoes_tipo.append(_tabela_resultados(rs))
    tabelas_html = "\n".join(seccoes_tipo)

    n_amostras = len({r["sample"] for r in resultados})
    n_parsers = len(por_parser)
    n_corridas = len(historico)
    if n_corridas == 1:
        nota_hist = (
            "<p>Histórico com 1 corrida — o gráfico de linha cresce "
            "a cada corrida da CI (semanal) ou manual.</p>"
        )
    else:
        nota_hist = (
            f"<p>Histórico com {n_corridas} corridas. "
            "Cada ponto é a acurácia média de um parser numa corrida.</p>"
        )

    html_content = f"""<!DOCTYPE html>
<html lang="pt">
<head>
    <meta charset="UTF-8">
    <title>nfe-bench — Benchmark de parsers NF-e / NFC-e / CT-e</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <h1>📊 nfe-bench — Benchmark de parsers</h1>
    <p>Comparação pública de precisão e velocidade entre parsers de
    documentos fiscais brasileiros (NF-e, NFC-e e CT-e). Última
    corrida: <strong>{html.escape(agora)}</strong> — {n_amostras}
    amostras, {n_parsers} parsers, {len(resultados)} medições.</p>

    <h2>Acurácia média por parser (corrida atual)</h2>
    {grafico_acuracia}

    <h2>Tempo mediano por parser (corrida atual)</h2>
    {grafico_tempo}

    <h2>Histórico — acurácia média por parser</h2>
    {nota_hist}
    {grafico_linha}

    <h2>Resultados por tipo de documento</h2>
    {tabelas_html}

    <p class="nota">Gerado por <code>scripts/gerar_site.py</code> a
    partir de <code>results/results.json</code> e do histórico em
    <code>results/historico.json</code>. Os gráficos são SVG inline,
    sem JavaScript nem dependências externas. ⚠️ tipo com símbolo
    indica que o parser devolveu um tipo de documento diferente do
    ground truth.</p>
</body>
</html>
"""

    SITE_DIR.mkdir(parents=True, exist_ok=True)
    with open(SITE_DIR / "index.html", "w", encoding="utf-8") as f:
        f.write(html_content)

    css_content = """body { font-family: Arial, sans-serif; margin: 40px; background: #f4f4f9; color: #333; }
h1 { color: #0066cc; }
h2 { color: #0066cc; margin-top: 32px; }
table { width: 100%; border-collapse: collapse; margin-top: 12px; background: #fff; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
th, td { padding: 10px 12px; border: 1px solid #ddd; text-align: left; }
th { background-color: #0066cc; color: white; }
tr:nth-child(even) { background-color: #f9f9f9; }
.ok { color: green; font-weight: bold; }
.error { color: red; font-weight: bold; }
.nota { color: #666; font-size: 0.9em; margin-top: 32px; }
svg { background: #fff; border: 1px solid #ddd; margin-top: 8px; }
"""
    with open(SITE_DIR / "style.css", "w", encoding="utf-8") as f:
        f.write(css_content)

    print(f"✅ Site gerado em {SITE_DIR}/index.html")
    print(f"✅ Histórico atualizado: {n_corridas} corrida(s) em {HISTORICO_FILE}")


if __name__ == "__main__":
    gerar_site()
