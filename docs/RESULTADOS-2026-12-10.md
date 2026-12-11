# Corrida conjunta Fases 1+2 — 2026-12-10

Primeira corrida completa do benchmark após as Fases 1 e 2, na cópia local
(`~/workspace/nfe-bench-check/`), Python 3.12.3, venv `.venv`, com
`pip install -e ".[parsers]"` (nfelib 3.4.0, PyNFe 0.6.5, erpbrasil.edoc 3.3.3).

## Resultado (72 medições: 18 amostras × 4 parsers)

| Parser | OK | Acurácia média | Tempo mediano |
|---|---|---|---|
| manual-xml (baseline) | 18/18 | 1.000 | 0.13 ms |
| nfelib | 18/18 | 1.000 | 13.23 ms |
| python-nfe (PyNFe) | 0/18 | 0.000 | 0.00 ms |
| erpbrasil.edoc | 0/18 | 0.000 | 0.00 ms |

- Baseline: acerta os 12 campos comparáveis nas 18 amostras (10 NF-e, 4 NFC-e, 4 CT-e),
  `tipo_ok` verdadeiro em todas.
- nfelib: acerta 18/18 depois das correções abaixo; ~100× mais lenta que o baseline
  (13 ms vs 0,13 ms — custo dos bindings gerados a partir do XSD).
- PyNFe e erpbrasil.edoc: 0/18, como previsto na Fase 1 — não expõem API pública
  de leitura; os adapters falham com mensagem legível. Não são parsers de leitura.

## Correções feitas durante a corrida (antes, 3 bugs; depois, 0)

1. **nfelib CT-e — `'type' object is not iterable`**: o adapter lia
   `vPrest.Comp` (a classe do elemento) em vez de `vPrest.comp` (a lista).
   Corrigido em `nfe_bench/parsers/nfelib.py`.
2. **nfelib NFC-e — `Unknown property ... infNFeSupl`**: os bindings v4.0
   rejeitam o elemento `<infNFeSupl>` (QR Code). O adapter volta a tentar
   com uma cópia temporária do XML sem esse elemento; o QR Code continua a
   ser lido do ficheiro original para `campos_extra`.
3. **Runner — acurácia 1.0 em parsers com erro**: quando `ok=False`, a
   acurácia ficava no valor inicial 1.0 e parsers falhados apareciam com
   "100%". Agora `ok=False` dá acurácia 0.0 (`nfe_bench/runner.py`).

## Artefactos gerados e verificados

- `results/results.json` (72 resultados), `results/historico.json`
  (2 entradas — o gerador do site foi corrido duas vezes e o histórico
  cresceu de 1 para 2 sem apagar a primeira).
- `docs/relatorio.md` (76 linhas), `dashboard.html`,
  `docs/site/index.html` + `docs/site/style.css` (27 KB, 3 gráficos SVG
  inline, sem JavaScript nem CDN).

## Por fazer

- Decidir o cDV das chaves por módulo 11 (hoje arbitrário, registado nas
  Fases 1 e 2).
- CT-e OS (modelo 67), dataset maior, parsers JS/TS, descrição do repo
  no GitHub, baseline duplicado, CI com o extra `parsers`.
- Subir tudo para o GitHub (nada foi enviado nesta corrida).
