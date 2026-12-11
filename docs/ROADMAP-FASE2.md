# Roadmap — Fase 2 (preparação, sem execução)

Data: 2026-12-10. Trabalho feito só por leitura de ficheiros e
pesquisa na web. **Nenhum código foi corrido, testado, importado
ou instalado nesta fase** — nem o código do repo, nem o código
novo. Tudo o que abaixo diz "por verificar por execução" é mesmo
por verificar: foi escrito a partir da documentação e da leitura
do repo, não de uma corrida. **A corrida conjunta das Fases 1+2
ainda está por fazer, a pedido do Fundador** — só depois, com as
duas fases prontas, é que se corre tudo junto.

## O que foi feito

### 1. CT-e — investigação e mapeamento

Fontes (consultadas em 2026-12-10, só documentação):
- Exemplo real de XML CT-e 4.00 (chave
  `42231019953889000400570010000001301002505340`): raiz
  `<cteProc>`, `<CTe><infCte Id="CTe...">`, `ide` com `cUF`,
  `cCT`, `CFOP`, `natOp`, `mod` 57, `serie`, `nCT`, `dhEmi`,
  `tpCTe`, `modal`, `toma3/toma`, `cMunIni/UFIni`,
  `cMunFim/UFFim`; `emit`, `rem`, `dest`; `vPrest` com
  `vTPrest`, `vRec` e `Comp` (`xNome`/`vComp`); `imp`;
  `infCTeNorm/infCarga` (`vCarga`, `proPred`, `infQ`) e
  `infModal/rodo` (`RNTRC`).
- Documentação da API TF Fiscal de CT-e (modelo 57, leiaute 4.00):
  `ide.toma` 0=remetente, 1=expedidor, 2=recebedor,
  3=destinatário, 4=outros; `emit`, `rem` e `dest` com CNPJ ou
  CPF; `vPrest.vTPrest > 0`; para `tpCTe=0` (Normal),
  `infCTeNorm` com `infCarga` e `infModal`.
- README da nfelib (PyPI 3.4.0): CT-e coberto, com
  `Cte.from_path()`; sem binding `CteProc` documentado.

Mapeamento decidido (documentado em `nfe_bench/base.py`):

| Campo-padrão | Origem no CT-e |
|---|---|
| chave_acesso | `infCte@Id` sem o prefixo "CTe" |
| numero_nfe | `ide/nCT` (nome mantido por compatibilidade — é o nCT) |
| serie | `ide/serie` |
| data_emissao | `ide/dhEmi` |
| cnpj_emitente / nome_emitente | `emit/CNPJ`, `emit/xNome` (transportadora) |
| cpf/cnpj/nome_destinatario | `dest/CPF`, `dest/CNPJ`, `dest/xNome` |
| quantidade_itens | **None** — sem correspondência (não há itens de venda) |
| valor_produtos | **None** — sem correspondência (não há vProd) |
| valor_total | `vPrest/vTPrest` |
| documento_tipo | "CT-e" |
| campos_extra | modelo, CFOP, natOp, modal, tpCTe, toma, remetente (CNPJ/CPF/nome), cMunIni/UFIni, cMunFim/UFFim, vRec, componentes (xNome/vComp), vCarga, proPred, quantidades da carga |

Decisões:
- O **destinatário** (`dest`) mapeia para os campos de
  destinatário; o **remetente** (`rem`) vai para `campos_extra`
  (`cnpj_remetente`, `cpf_remetente`, `nome_remetente`).
- Campos `None` no ground truth são "não aplicáveis": o runner
  ignora-os na acurácia (não contam como erro nem como acerto).
- O CT-e OS (modelo 67) NÃO está coberto — raiz e estrutura
  próprias; fica fora desta fase.

### 2. NFC-e — investigação

Fontes: guias Sankhya, VendaSimples, Sisfood e Carbono Fiscal
(consultados em 2026-12-10).
- NFC-e = modelo 65, criada pelo Ajuste SINIEF 19/2016, venda
  presencial ao consumidor final no balcão; substitui o cupom
  fiscal do ECF e o CF-e-SAT.
- Usa o **mesmo leiaute XML da NF-e** e o mesmo certificado; o que
  a distingue é `ide/mod = 65`, o destinatário **opcional** (o CPF
  do consumidor é opcional na maioria das vendas; sem `<dest>` a
  venda é anónima) e o grupo `infNFeSupl` com QR Code e `urlChave`.
- O Ajuste SINIEF 12/2026 revogou a proibição de emitir NFC-e para
  adquirente com CNPJ — por isso uma amostra com destinatário CNPJ
  é válida.
- Não aceita carta de correção; cancelamento até 30 minutos.

O baseline e o adapter da nfelib detetam o tipo por `ide/mod`
(65 = NFC-e, 55 = NF-e) e devolvem `documento_tipo` em
conformidade; `qrCode`/`urlChave` vão para `campos_extra`.

### 3. Baseline alargado (`nfe_bench/baseline.py`)

- Deteção do tipo: `<infCte>` presente → CT-e (raiz `<CTe>` nua
  ou `<cteProc>`); senão NF-e/NFC-e por `ide/mod`.
- `_parse_nfe()` (55/65) e `_parse_cte()` (57) separados; ambos
  devolvem os 12 campos + `documento_tipo` + `campos_extra`.
- As 10 amostras NF-e da Fase 1 não foram alteradas e o
  comportamento para elas é o mesmo de antes, com os dois campos
  novos acrescentados.

### 4. Adapter nfelib para CT-e e NFC-e (`nfe_bench/parsers/nfelib.py`)

- Deteção do tipo por leitura rápida da raiz (stdlib
  `ElementTree`, sem importar o baseline).
- NF-e/NFC-e: caminho existente (`NfeProc`/`Nfe`), agora com
  `documento_tipo` e `campos_extra` (inclui `qrCode`/`urlChave`
  de `infNFeSupl`, via `getattr` — nome do atributo por
  confirmar por execução).
- CT-e: `from nfelib.cte.bindings.v4_0.cte_v4_00 import Cte`;
  `Cte.from_path()` sobre ficheiros com raiz `<CTe>` nua. Os
  atributos seguem os nomes dos elementos do XSD (`infCte.ide.nCT`,
  `infCte.vPrest.vTPrest`, `infCte.vPrest.Comp`, etc.), por
  confirmar por execução.
- **Ficheiros `<cteProc>` levantam um `RuntimeError` legível**:
  não há binding `CteProc` documentado no README da nfelib —
  a mesma regra da Fase 1 (não inventar chamadas). As amostras
  de CT-e do dataset usam raiz `<CTe>` nua por essa razão.
- PyNFe e erpbrasil.edoc não foram alterados: continuam sem API
  de leitura (ver Fase 1) e, por isso, também não leem CT-e nem
  NFC-e — o erro legível mantém-se.

### 5. Dataset — 8 amostras novas com ground truth

Todas sintéticas, CNPJs/CPFs/nomes/valores fictícios. Cada
amostra tem o seu `.json` com os 12 campos + `documento_tipo`;
os valores foram lidos dos XMLs escritos (não inventados à
parte). As chaves seguem o layout oficial (cUF + AAMM + CNPJ +
modelo + série + número + tpEmis + cNF/cCT + cDV), mas o dígito
verificador (cDV) é arbitrário — **não foi calculado por módulo
11 nem validado**, como na Fase 1. Os QR Codes das NFC-e são
ilustrativos (chave + parâmetros), não assinados.

#### CT-e (modelo 57, leiaute 4.00, raiz `<CTe>` nua)

| Amostra | nCT | Tomador | vTPrest | Componentes |
|---|---|---|---|---|
| cte-001-transporte-sp-rj | 123 | remetente (0) | 850.00 | FRETE 700.00 + PEDAGIO 150.00 |
| cte-002-transporte-pr | 45 | remetente (0) | 420.50 | FRETE 380.50 + SEGURO 40.00 |
| cte-003-transporte-aereo-mg-sp | 1000 | destinatário (3) | 1250.75 | FRETE 1100.75 + TAXA EMBARQUE 150.00 |
| cte-004-transporte-ba | 7 | destinatário (3) | 99.90 | FRETE 99.90 |

Cobertura: modais rodoviário (01) e aéreo (02); remetente CNPJ
e CPF (pessoa física, cte-002); destinatário CNPJ e CPF
(cte-003); séries 1 e 2; tomador remetente e destinatário;
vCarga 500.00–12500.00. Em cada amostra, a soma dos `vComp`
bate com `vTPrest` (verificado à mão).

#### NFC-e (modelo 65)

| Amostra | nNF | Itens | Destinatário | vNF |
|---|---|---|---|---|
| nfce-001-varejo-sp | 100 | 2 | CPF | 21.40 (12.50 + 8.90) |
| nfce-002-varejo-rj | 250 | 3 | sem `<dest>` | 22.73 (9.99 + 5.49 + 7.25) |
| nfce-003-varejo-pr | 15 | 1 | CNPJ | 45.00 |
| nfce-004-varejo-rs | 999 | 3 | CPF | 54.20 (32.90 + 11.50 + 9.80) |

Cobertura: consumidor identificado por CPF, por CNPJ e não
identificado (sem `<dest>`); 1 a 3 itens; valores pequenos de
retalho; séries 1 e 2. Em cada amostra, `vProd` do `ICMSTot` é
a soma dos `vProd` dos itens (verificado à mão).

Total do dataset: 18 amostras (10 NF-e + 4 NFC-e + 4 CT-e).

### 6. Runner alargado (`nfe_bench/runner.py`)

- Corre sobre todos os `*.xml` em `data/samples/` — NF-e, NFC-e
  e CT-e (o `glob` já os apanhava; nada a mudar aqui).
- Acurácia: ignora campos do ground truth com valor `None`
  (não aplicáveis) e ignora `documento_tipo`/`campos_extra`
  (metadados, não campos comparáveis). Se nenhum campo for
  comparável, a acurácia fica 1.0 (não é o caso de nenhuma
  amostra atual).
- Cada resultado ganha dois campos **novos** (os existentes não
  mudam — formato compatível): `documento_tipo` (devolvido pelo
  parser; se o parse falhar, o do ground truth, só como
  referência) e `tipo_ok` (True/False quando o parse foi OK e o
  ground truth tem `documento_tipo`; None quando o parse falhou).
- `scripts/gerar_relatorio.py` não foi alterado: lê os mesmos
  campos de antes e continua a funcionar com os resultados novos.

### 7. Site estático (`scripts/gerar_site.py` → `docs/site/`)

- Gera `docs/site/index.html` + `docs/site/style.css`, sem
  dependências de build nem CDN; gráficos em SVG inline, sem
  JavaScript. Basta abrir o `index.html` no navegador.
- Conteúdo: última corrida (data, nº de amostras/parsers/
  medições), gráfico de barras da acurácia média por parser,
  gráfico de barras do tempo mediano por parser, gráfico de linha
  da acurácia média por parser ao longo do histórico, e tabelas
  de resultados por tipo de documento (NF-e, NFC-e, CT-e).
  Um ⚠️ junto ao tipo assinala `tipo_ok = False`.
- Histórico (`results/historico.json`): lista de resumos de
  corrida — data (UTC, ISO), nº de resultados, amostras, e por
  parser acurácia média, tempo mediano, nº OK e nº total. Cada
  execução do script acrescenta a corrida atual; se o ficheiro
  não existir, é criado com a corrida atual. **Nunca são
  inventados dados de corridas passadas**: com uma só corrida, o
  gráfico de linha mostra os pontos e avisa que o histórico
  cresce a cada corrida.

### 8. CI e documentação

- `.github/workflows/benchmark.yml`: novo passo "Gera o site
  estático" (`python scripts/gerar_site.py`) depois do relatório;
  o passo de commit passa a incluir `docs/site/` e a mensagem
  passa a "chore: atualiza resultados do benchmark e site
  [skip ci]".
- `README.md`: secção "CT-e e NFC-e" (mapeamento e campos sem
  correspondência), dataset com as 18 amostras em 3 tabelas,
  secção "Site estático" (como gerar e ver), quickstart com o
  `gerar_site.py`, roadmap com os dois itens da Fase 2 marcados.
- `nfe_bench/parsers/__init__.py`: estado do adapter nfelib
  atualizado (CT-e/NFC-e, limite do `<cteProc>`).

## O que ficou por fazer

- **Corrida conjunta das Fases 1+2** (a pedido do Fundador): é o
  próximo passo, com autorização para correr código — ver a lista
  abaixo.
- **CT-e OS (modelo 67)**: fora desta fase, por ter raiz e
  estrutura próprias.
- **Dataset maior, a sério**: o roadmap original fala em milhares
  de XMLs e layouts 2.00 → 4.00. As 18 amostras são um primeiro
  passo, não o objetivo final.
- **Parsers em JS/TS** (benchmark multilinguagem): continua em
  aberto no roadmap.
- **Descrição do repo no GitHub** ("AI-powered document analyzer
  …") continua a não corresponder ao README — fica para corrigir
  no GitHub.
- **Baseline duplicado** (`nfe_bench/nfe_bench/baseline.py`):
  continua por decidir se se apaga a cópia.
- **CI sem o extra `parsers`**: o workflow instala só
  `pip install -e .`, por isso os adapters continuam sem ser
  testados na CI.

## Por verificar por execução (lista honesta)

Nada disto foi corrido — é o que a corrida conjunta das Fases
1+2, quando autorizada, tem de confirmar:

- [ ] `python -m nfe_bench.runner` corre sem erros com os 18
  XMLs e os 18 ground truths; o baseline acerta os campos
  comparáveis em todas as amostras e `tipo_ok` é True em todas.
- [ ] Nas 4 amostras CT-e, o baseline devolve `quantidade_itens`
  e `valor_produtos` a None e o runner não os conta como erro
  (acurácia calculada só sobre os 10 campos comparáveis).
- [ ] Na amostra nfce-002 (sem `<dest>`), o baseline devolve os
  3 campos do destinatário a None e o runner ignora-os.
- [ ] O adapter da nfelib lê de facto as 4 amostras CT-e
  (`Cte.from_path` sobre `<CTe>` nu) e as 4 NFC-e, com os nomes
  de atributos usados (`infCte.ide.nCT`, `vPrest.vTPrest`,
  `vPrest.Comp`, `infNFeSupl.qrCode/urlChave`, `infCTeNorm`,
  `toma3/toma`) confirmados; em especial, confirmar que os
  bindings aceitam os XMLs sintéticos mínimos (sem `enderEmit`,
  `transp`, `infCarga` completo, etc.).
- [ ] O adapter da nfelib, perante um ficheiro `<cteProc>`,
  falha de facto com a mensagem legível escrita (não com outro
  erro) — e o baseline lê esse mesmo ficheiro.
- [ ] `python scripts/gerar_site.py` gera `docs/site/index.html`
  e `style.css` válidos (abrir no navegador), atualiza
  `results/historico.json` com a corrida atual, e uma segunda
  corrida acrescenta uma segunda entrada ao histórico sem apagar
  a primeira.
- [ ] A CI corre de ponta a ponta com o passo do site e commita
  `results/` e `docs/site/`.
- [ ] `pip install -e ".[parsers]"` continua a instalar as três
  libs da Fase 1 (nada mudou nas dependências).
- [ ] As chaves de acesso das 8 amostras novas têm 44 dígitos e
  os totais batem com a soma dos itens/componentes (revisto à
  mão nesta fase; confirmar por execução).
- [ ] O dígito verificador (cDV) das chaves sintéticas — por
  decidir se vale a pena calculá-lo por módulo 11 nas amostras
  futuras, ou se fica como está, documentado.
- [ ] Os QR Codes das NFC-e são ilustrativos e não assinados —
  confirmar que nenhum parser tenta validá-los (não devem).
