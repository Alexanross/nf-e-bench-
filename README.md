[README.md](https://github.com/user-attachments/files/32837962/README.md)
# 📊 nfe-bench

> Benchmark open source de parsers de documentos fiscais brasileiros (NF-e, NFC-e, CT-e).

![CI](https://github.com/Alexanross/nf-e-bench-/actions/workflows/benchmark.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Licença](https://img.shields.io/badge/licença-MIT-green)

🔗 **[Ver o dashboard ao vivo](https://alexanross.github.io/nf-e-bench-/site/)** — acurácia e tempo por parser, histórico de corridas e resultados por tipo de documento.

## Por que existe?

Quem integra NF-e no Brasil escolhe parser **no escuro**. Não existe comparação
pública de precisão e velocidade entre as ferramentas disponíveis. Este repositório
mede isso de forma **reprodutível, automatizada e contínua**.

## Como funciona?

1. **Dataset**: XMLs de NF-e, NFC-e e CT-e (exemplos públicos e sintéticos) em `data/samples/`
2. **Ground truth**: para cada XML, um `.json` com os valores corretos
3. **Runners**: cada parser implementa a mesma interface (`parse(xml) -> dict`)
4. **Métricas**: acurácia campo a campo + tempo de execução (mediana de N repetições)
5. **CI**: GitHub Actions re-executa o benchmark toda semana, publica os resultados e atualiza o site estático

## 🚀 Quickstart

```bash
git clone https://github.com/Alexanross/nf-e-bench-.git
cd nfe-bench
pip install -e .

# roda o benchmark
python -m nfe_bench.runner

# gera o relatório em Markdown
python scripts/gerar_relatorio.py

# gera o site estático (docs/site/)
python scripts/gerar_site.py
```

Resultados em `results/results.json`, `docs/relatorio.md` e `docs/site/index.html`.

## 🧩 Como adicionar um parser

1. Instale a lib: `pip install pynfe` (ou a que for)
2. Crie `nfe_bench/parsers/python_nfe.py`:

```python
from pathlib import Path
from ..base import NFeParser

class PythonNFeParser(NFeParser):
    name = "python-nfe"
    install_hint = "pip install pynfe"

    def parse(self, xml_path: Path) -> dict:
        # extraia e retorne o mesmo conjunto de campos dos demais parsers
        ...
```

3. Registre em `nfe_bench/runner.py` em `get_parsers()` (o import
   vai dentro de `try/except` e o adapter só entra quando a lib
   está instalada — ver os adapters existentes em
   `nfe_bench/parsers/`)

Campos-padrão extraídos: `chave_acesso`, `numero_nfe`, `serie`, `data_emissao`,
`cnpj_emitente`, `nome_emitente`, `cpf_destinatario`, `cnpj_destinatario`,
`nome_destinatario`, `quantidade_itens`, `valor_produtos`, `valor_total`,
mais `documento_tipo` (`"NF-e"`, `"NFC-e"` ou `"CT-e"`) e `campos_extra`
(dict com os campos próprios de cada tipo de documento).

## 📄 CT-e e NFC-e

- **NFC-e (modelo 65)**: usa o mesmo leiaute da NF-e; distingue-se por
  `ide/mod = 65`, pela venda ao consumidor final no balcão, pelo
  destinatário opcional (pode nem existir `<dest>`) e pelo grupo
  `infNFeSupl` (QR Code + `urlChave`). O mapeamento dos 12 campos é
  o mesmo da NF-e.
- **CT-e (modelo 57, leiaute 4.00)**: documenta uma prestação de
  serviço de transporte — `numero_nfe` recebe o `nCT`, `valor_total`
  recebe `vPrest/vTPrest`, e o destinatário da carga (`dest`) mapeia
  para os campos de destinatário; o remetente (`rem`) vai para
  `campos_extra`. Dois campos **não têm correspondência** no CT-e e
  ficam a `None` (o runner ignora-os na acurácia): `quantidade_itens`
  (o CT-e não tem itens de venda) e `valor_produtos` (não há `vProd`).
  O mapeamento completo, com os campos extra (modal, tomador, carga,
  componentes do frete), está documentado em `nfe_bench/base.py` e em
  `docs/ROADMAP-FASE2.md`. O CT-e OS (modelo 67) não está coberto.

O adapter da nfelib lê CT-e com `Cte.from_path` (ficheiros com raiz
`<CTe>` nua, como as amostras do dataset); ficheiros `<cteProc>` não
têm binding documentado e devolvem um erro legível.

## 🎯 Parsers que queremos incluir

- [x] [python-nfe](https://github.com/TadaSoftware/PyNFe) — adapter em
  `nfe_bench/parsers/python_nfe.py` (`pip install pynfe>=0.6.5`).
  Atenção: a PyNFe não tem API pública de leitura de XML (ver
  `docs/ROADMAP-FASE1.md`); o adapter regista esse facto como erro
  legível em vez de inventar uma chamada.
- [x] [nfelib](https://github.com/erpbrasil/nfelib) — adapter real em
  `nfe_bench/parsers/nfelib.py` (`pip install nfelib>=3.4.0`), a
  única das três com API de parse documentada
  (`NfeProc.from_path`). A leitura não precisa de certificado.
- [x] [erpbrasil.edoc](https://github.com/erpbrasil/erpbrasil.edoc) —
  adapter em `nfe_bench/parsers/erpbrasil_edoc.py`
  (`pip install erpbrasil.edoc>=3.3.3`). Atenção: é uma camada de
  transmissão e exige certificado A1 só para instanciar a classe;
  não há API pública de leitura de XML (ver `docs/ROADMAP-FASE1.md`).
- [ ] Parsers em JS/TS (já pensando no benchmark multilinguagem)
- [ ] O seu! 🙌

Para correr o benchmark com os adapters instalados:

```bash
pip install -e ".[parsers]"
python -m nfe_bench.runner
```

Sem o extra `parsers`, só o baseline corre — os adapters são
incluídos apenas quando a lib correspondente está instalada.

## 📦 Dataset

18 amostras sintéticas em `data/samples/`, cada uma com o seu ficheiro
de ground truth `.json` com os 12 campos + `documento_tipo`.
Todos os CNPJs, CPFs, nomes e valores são fictícios — nunca
commite documentos fiscais reais. As chaves de acesso seguem o
layout oficial, mas o dígito verificador (cDV) é arbitrário — não
foi calculado por módulo 11 (ver `docs/ROADMAP-FASE1.md`).

### NF-e (10 amostras, modelo 55)

| Amostra | Itens | Destinatário | Valor total | Cobre |
|---|---|---|---|---|
| `nfe-001-venda-sp` | 1 | CPF | 100.00 | caso base (SP, série 1) |
| `nfe-002-venda-rj` | 2 | CPF | 250.50 | vários itens, RJ, série 2 |
| `nfe-003-venda-mg` | 3 | CNPJ | 246.00 | destinatário empresa (CNPJ) |
| `nfe-004-venda-pr` | 5 | CPF | 150.00 | 5 itens, série 3 |
| `nfe-005-servico-sp` | 2 | CNPJ | 1500.00 | valor alto, destinatário CNPJ |
| `nfe-006-venda-ba` | 1 | CPF | 999.99 | valor com centavos |
| `nfe-007-venda-rs` | 3 | CPF | 200.00 | soma com casas decimais (33.33 + 66.67) |
| `nfe-008-venda-pe` | 2 | CNPJ | 500.00 | número alto (1000) |
| `nfe-009-venda-go` | 5 | CPF | 100.00 | 5 itens, série 4 |
| `nfe-010-venda-sc` | 3 | CPF | 250.00 | 3 itens, SC |

### NFC-e (4 amostras, modelo 65)

| Amostra | Itens | Destinatário | Valor total | Cobre |
|---|---|---|---|---|
| `nfce-001-varejo-sp` | 2 | CPF | 21.40 | venda de balcão com CPF |
| `nfce-002-varejo-rj` | 3 | sem dest | 22.73 | consumidor não identificado |
| `nfce-003-varejo-pr` | 1 | CNPJ | 45.00 | destinatário empresa |
| `nfce-004-varejo-rs` | 3 | CPF | 54.20 | 3 itens, número alto (999) |

### CT-e (4 amostras, modelo 57)

| Amostra | Tomador | Valor total | Cobre |
|---|---|---|---|
| `cte-001-transporte-sp-rj` | remetente | 850.00 | rodoviário, rem/dest CNPJ, 2 componentes (frete + pedágio) |
| `cte-002-transporte-pr` | remetente | 420.50 | remetente CPF (pessoa física) |
| `cte-003-transporte-aereo-mg-sp` | destinatário | 1250.75 | modal aéreo, destinatário CPF, série 2 |
| `cte-004-transporte-ba` | destinatário | 99.90 | valor baixo, 1 componente |

## 🌐 Site estático

`scripts/gerar_site.py` lê `results/results.json` e gera um site
autocontido em `docs/site/` (`index.html` + `style.css`, sem
dependências de build nem CDN — os gráficos são SVG inline):

- acurácia média por parser e tempo mediano por parser (corrida atual)
- gráfico de linha da acurácia média por parser ao longo das corridas
- tabelas de resultados por tipo de documento (NF-e, NFC-e, CT-e)

O histórico vive em `results/historico.json`: cada corrida da CI (ou
manual) acrescenta um resumo (data, acurácia média e tempo mediano
por parser). Com uma só corrida, o gráfico mostra o ponto e avisa que
o histórico cresce a cada corrida — nunca são inventados dados de
corridas passadas. Para ver o site, abre `docs/site/index.html` no
navegador.

## 🗺️ Roadmap

- [x] Estrutura base + parser baseline (ElementTree puro)
- [x] Métricas de acurácia e tempo
- [x] CI semanal no GitHub Actions
- [x] Adapters para as libs mais usadas (Fase 1 — ver
  `docs/ROADMAP-FASE1.md`)
- [x] Dataset maior — 10 amostras sintéticas com ground truth
  (Fase 1; o objetivo de milhares de XMLs, layouts 2.00 → 4.00,
  continua em aberto)
- [x] Suporte a CT-e e NFC-e (Fase 2 — ver `docs/ROADMAP-FASE2.md`)
- [x] Site estático com gráficos e histórico (Fase 2 — `docs/site/`)

## ⚖️ Aviso legal

Use apenas XMLs públicos ou sintéticos. **Nunca** commite documentos fiscais
reais contendo dados de terceiros.

## 🤝 Contribuindo

Veja [CONTRIBUTING.md](CONTRIBUTING.md). Toda contribuição é bem-vinda —
de novos parsers a novos casos de teste!

## Licença

[MIT](LICENSE)
