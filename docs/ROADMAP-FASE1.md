# Roadmap — Fase 1 (preparação, sem execução)

Data: 2026-12-10. Trabalho feito só por leitura de ficheiros e
pesquisa na web. **Nenhum código foi corrido, testado, importado
ou instalado nesta fase** — nem o código do repo, nem o código
novo. Tudo o que abaixo diz "por verificar por execução" é mesmo
por verificar: foi escrito a partir da documentação das libs e da
leitura do repo, não de uma corrida.

## O que foi feito

### 1. Adapters para as três libs (em `nfe_bench/parsers/`)

| Adapter | Ficheiro | Pacote PyPI | Estado |
|---|---|---|---|
| nfelib | `nfe_bench/parsers/nfelib.py` | `nfelib>=3.4.0` | Adapter real |
| PyNFe | `nfe_bench/parsers/python_nfe.py` | `pynfe>=0.6.5` | Sem API de leitura — erro legível |
| erpbrasil.edoc | `nfe_bench/parsers/erpbrasil_edoc.py` | `erpbrasil.edoc>=3.3.3` | Sem API de leitura — erro legível |

Também criado: `nfe_bench/parsers/__init__.py` (só documentação
do estado de cada adapter).

#### nfelib — o único adapter real

Fonte: PyPI `nfelib` 3.4.0 e README da nfelib (akretion/nfelib).

API usada, documentada:

```python
from nfelib.nfe.bindings.v4_0.proc_nfe_v4_00 import NfeProc
nfe_proc = NfeProc.from_path("...xml")   # from_xml(xml) também existe
nfe_proc.NFe.infNFe.emit.CNPJ           # '59594315000157'
```

Os 12 campos são extraídos dos atributos do binding
(`infNFe.Id`, `ide.nNF`, `ide.serie`, `ide.dhEmi`/`dEmi`,
`emit.CNPJ`, `emit.xNome`, `dest.CPF`, `dest.CNPJ`, `dest.xNome`,
`len(infNFe.det)`, `total.ICMSTot.vProd`, `total.ICMSTot.vNF`),
com normalização de tipos: os bindings podem devolver `str`,
`int`, `Decimal` ou `datetime` — o adapter converte para os
tipos do ground truth (strings para número/série/data, `float`
para valores, `int` para a quantidade de itens). Se o ficheiro
tiver raiz `<NFe>` nua em vez de `<nfeProc>`, há fallback para
`Nfe.from_path()` (`nfelib.nfe.bindings.v4_0.nfe_v4_00`).

A leitura não precisa de certificado nem de configuração: assinar
e transmitir é que precisam de certificado A1 (extras
`nfelib[sign]` / `nfelib[soap]`). A validação contra o XSD
(`validate_xml()`) não é feita — o benchmark mede a leitura, e os
XMLs sintéticos do dataset são mínimos.

#### PyNFe — achado: não há o que adaptar

Fonte: PyPI `pynfe` 0.6.5 (fev. 2026), LGPL-3.0, e README do
TadaSoftware/PyNFe.

A PyNFe é uma biblioteca de interface com os webservices da
SEFAZ: montar a nota a partir de entidades, serializar para XML,
assinar e transmitir. A API pública documentada é de emissão
(`SerializacaoXML.exportar`, `Validacao`,
`ComunicacaoSefaz(uf, certificado, senha, homologacao)`,
`AssinaturaA1`). A comunicação com a SEFAZ precisa de
certificado digital A1.

A leitura de um XML existente **não está implementada**: no
próprio código da lib, `SerializacaoXML.importar(origem)` levanta
`Exception('Metodo nao implementado')`.

Decisão: o adapter **não** inventa uma chamada à PyNFe e **não**
lê o XML com outra lib por baixo do pano (isso seria medir o
baseline e atribuir o resultado à PyNFe). O `parse()` levanta um
`RuntimeError` legível e o runner regista o parser como erro
(`ok=False`) nessa amostra. Se uma versão futura implementar
`importar()`, o adapter é o sítio para o ligar.

#### erpbrasil.edoc — achado: camada de transmissão, não de leitura

Fonte: PyPI `erpbrasil.edoc` 3.3.3 (18 nov. 2026), MIT.

A lib transmite documentos fiscais para os webservices das
SEFAZ/prefeituras. Uso documentado:

```python
from erpbrasil.assinatura.certificado import Certificado
from erpbrasil.edoc.nfe import NFe
from erpbrasil.transmissao import TransmissaoSOAP

certificado = Certificado("certificado-a1.pfx", "senha")
transmissao = TransmissaoSOAP(certificado, Session())
nfe = NFe(transmissao, "35", versao="4.00", ambiente="2")
```

Ou seja: só para instanciar a classe já é preciso um certificado
digital A1 e uma transmissão SOAP — e mesmo assim não há nenhum
método documentado para ler um XML existente. A própria nfelib
descreve a erpbrasil.edoc como "the historical transmission
library" e recomenda os adaptadores de
`nfelib.nfe.ws.edoc_legacy` para quem precisa dela.

Decisão: o adapter **não** instancia `NFe` (exigiria um ficheiro
de certificado que o benchmark não tem nem deve ter) e **não**
inventa uma chamada de leitura. O `parse()` levanta um
`RuntimeError` legível, como no caso da PyNFe.

### 2. Registo no runner e dependências

- `nfe_bench/runner.py` — `get_parsers()` agora importa cada
  adapter dentro de `try/except` e só o inclui quando a lib
  correspondente está instalada (`LIB_AVAILABLE`). O baseline
  continua sempre. Quando a lib está instalada mas não consegue
  ler (PyNFe, erpbrasil.edoc), o erro do `parse()` é registado
  pelo runner como `ok=False` com a mensagem — sem quebrar as
  outras medições.
- `pyproject.toml` — `[project.optional-dependencies] parsers`
  preenchido com os pacotes reais e as versões mínimas
  investigadas: `pynfe>=0.6.5`, `nfelib>=3.4.0`,
  `erpbrasil.edoc>=3.3.3`. Instalar com
  `pip install -e ".[parsers]"`.

### 3. Correção da CI e de nomes

- `.github/workflows/benchmark.yml` chamava
  `python scripts/generate_report.py`, ficheiro que **não
  existe** — corrigido para `python scripts/gerar_relatorio.py`
  (o ficheiro real). Sem esta correção, o passo "Gera o
  relatório" da CI falhava sempre.
- README: `python scripts/generate_report.py` corrigido para
  `gerar_relatorio.py`; "Resultados em `results/report.md`"
  corrigido para `docs/relatorio.md` (é onde
  `gerar_relatorio.py` escreve); `available_parsers()` corrigido
  para `get_parsers()` (o nome real no runner);
  `pip install python-nfe` corrigido para `pip install pynfe`
  (o nome real do pacote no PyPI).

### 4. Dataset maior — 10 amostras sintéticas com ground truth

Antes: 1 amostra (`nfe-001-venda-sp.xml`), sem ficheiro de ground
truth. Agora: 10 amostras em `data/samples/`, todas NF-e 4.00
sintéticas, cada uma com o seu `.json` de ground truth com os 12
campos (incluído o `.json` da amostra original, que não existia —
a amostra original em si não foi alterada).

| Amostra | Itens | Destinatário | vProd / vNF |
|---|---|---|---|
| nfe-001-venda-sp | 1 | CPF | 100.00 |
| nfe-002-venda-rj | 2 | CPF | 250.50 |
| nfe-003-venda-mg | 3 | CNPJ | 246.00 |
| nfe-004-venda-pr | 5 | CPF | 150.00 |
| nfe-005-servico-sp | 2 | CNPJ | 1500.00 |
| nfe-006-venda-ba | 1 | CPF | 999.99 |
| nfe-007-venda-rs | 3 | CPF | 200.00 |
| nfe-008-venda-pe | 2 | CNPJ | 500.00 |
| nfe-009-venda-go | 5 | CPF | 100.00 |
| nfe-010-venda-sc | 3 | CPF | 250.00 |

Cobertura: 1, 2, 3 e 5 itens; destinatários CPF e CNPJ; séries
1, 2, 3 e 4; 8 UFs; valores de 100.00 a 1500.00, incluindo
centavos (999.99) e somas com casas decimais (33.33 + 66.67).

Convenção dos ground truths (igual à do `BaselineParser`):
`numero_nfe` e `serie` como strings, `data_emissao` como a
string de `dhEmi`, valores como `float`, campo ausente
(CPF ou CNPJ do destinatário) como `null`, `quantidade_itens`
como `int`. Em cada amostra, `vProd` do `ICMSTot` é a soma dos
`vProd` dos itens — verificado à mão ao escrever os ficheiros.

Todos os CNPJs, CPFs, nomes e valores são fictícios. As chaves
de acesso seguem o layout (cUF + AAMM + CNPJ + modelo 55 +
série + número + tpEmis + cNF + cDV), mas o dígito verificador
(cDV) é arbitrário — **não foi calculado por módulo 11 nem
validado**, porque o benchmark só compara a string da chave.
Nunca commitar documentos fiscais reais.

### 5. README atualizado

Secção de parsers (três adapters marcados como feitos, com
`install_hint` e o aviso sobre PyNFe/erpbrasil.edoc), secção de
dataset com a tabela das 10 amostras, e roadmap atualizado
(adapters e dataset maior marcados; CT-e/NFC-e e site estático
ficam para a Fase 2).

## O que ficou por fazer (Fase 2)

- **Suporte a CT-e e NFC-e**: amostras sintéticas de CT-e
  (modelo 57) e NFC-e (modelo 65), campos-padrão próprios e
  adapters/parsers para esses documentos. Nota: a nfelib já tem
  bindings de CT-e (`nfelib.cte.bindings.v4_0.cte_v4_00`), o que
  a torna o ponto de partida natural.
- **Site estático com gráficos e histórico**: gerar a partir de
  `results/results.json` (o `dashboard.html` e o
  `scripts/gerar_dashboard.py` já existem como base), com
  histórico de corridas da CI.
- **Dataset maior, a sério**: o roadmap original fala em milhares
  de XMLs e layouts 2.00 → 4.00. As 10 amostras da Fase 1 são um
  primeiro passo, não o objetivo final.

## Decisões tomadas

1. **Não inventar APIs.** Quando uma lib não tem API pública de
   leitura (PyNFe, erpbrasil.edoc), o adapter diz isso com um
   erro legível em vez de fingir que lê. Um parser que falha com
   uma mensagem clara é um resultado de benchmark válido; um
   parser que copia o baseline por baixo do pano é um resultado
   falso.
2. **Código calcula, agente usa** — o mesmo princípio já usado
   noutros projetos: os valores de ground truth foram lidos dos
   XMLs escritos, não inventados à parte.
3. **Adapters opcionais.** Nada muda para quem instala só o
   projeto base: sem as libs, só o baseline corre.
4. **Nomes alinhados sem apagar ficheiros.** A CI e o README
   passaram a chamar os scripts pelos nomes reais
   (`gerar_relatorio.py`, `gerar_dashboard.py`); nenhum ficheiro
   foi apagado ou renomeado.

## Por verificar por execução (lista honesta)

Nada disto foi corrido — é o primeiro passo da verificação, a
fazer numa próxima fase com autorização para correr código:

- [ ] `pip install -e ".[parsers]"` instala as três libs nas
  versões mínimas indicadas.
- [ ] `python -m nfe_bench.runner` corre sem erros com os 10
  XMLs e os 10 ground truths; o baseline acerta 12/12 campos
  em todas as amostras.
- [ ] O adapter da nfelib lê de facto as 10 amostras e devolve
  os 12 campos nos tipos certos (em especial `dhEmi` como
  string ISO e `vProd`/`vNF` como `float`); confirmar que os
  bindings aceitam os XMLs sintéticos mínimos (sem `enderEmit`,
  `transp` etc.) e que o fallback para raiz `<NFe>` nua não é
  preciso aqui.
- [ ] Os adapters da PyNFe e da erpbrasil.edoc, com as libs
  instaladas, falham de facto com as mensagens legíveis
  escritas (e não com um `ImportError` ou outro erro).
- [ ] Os adapters da PyNFe e da erpbrasil.edoc, sem as libs
  instaladas, são de facto excluídos pelo `get_parsers()` e o
  runner corre só com o baseline.
- [ ] A CI (`benchmark.yml`) corre de ponta a ponta com o nome
  de script corrigido e publica os resultados.
- [ ] As chaves de acesso das amostras novas têm 44 dígitos e
  os totais `vProd`/`vNF` batem com a soma dos itens (revisto
  à mão nesta fase; confirmar por execução).
- [ ] O dígito verificador (cDV) das chaves sintéticas — por
  decidir se vale a pena calculá-lo por módulo 11 nas amostras
  futuras, ou se fica como está, documentado.

## Outros achados (não resolvidos nesta fase)

- **Baseline duplicado**: existe `nfe_bench/nfe_bench/baseline.py`,
  uma cópia do `nfe_bench/baseline.py`, com o mesmo conteúdo.
  Não foi apagado nesta fase (fora do âmbito); fica para decidir
  se se apaga a cópia ou se é intencional.
- **CI sem o extra `parsers`**: o workflow instala só
  `pip install -e .`, por isso os adapters nem sequer são
  testados na CI até se mudar para `pip install -e ".[parsers]"`.
  Fica para a fase de verificação.
- **Descrição do repo no GitHub** ("AI-powered document analyzer
  that runs 100% in your browser") não corresponde ao README
  (benchmark de parsers). Fica para corrigir no GitHub.
