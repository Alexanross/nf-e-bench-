"""Adapters de parsers de terceiros para o benchmark.

Cada módulo aqui implementa (ou tenta implementar) a interface
``NFeParser`` definida em ``nfe_bench/base.py``.

Estado na Fase 1 (por verificar por execução):

- ``nfelib`` — adapter real, usa a API pública de parse da lib.
  Na Fase 2 passou a cobrir também CT-e (``Cte.from_path`` sobre
  ``<CTe>`` nu) e NFC-e (mesmos bindings da NF-e, modelo 65).
  Ficheiros ``<cteProc>`` não têm binding documentado e levantam
  um erro legível (ver ``docs/ROADMAP-FASE2.md``).
- ``python_nfe`` (PyNFe) — a lib NÃO expõe API pública de leitura de
  XML; o adapter regista esse facto como erro legível em vez de
  inventar uma chamada.
- ``erpbrasil_edoc`` — a lib é uma camada de transmissão e exige
  certificado A1 só para instanciar a classe; não há API pública de
  leitura de XML, por isso o adapter regista esse facto como erro
  legível.

Os adapters nunca são importados de forma obrigatória: o runner
importa-os dentro de ``try/except`` e só os inclui quando a lib
correspondente está instalada (ver ``nfe_bench/runner.py``).
"""
