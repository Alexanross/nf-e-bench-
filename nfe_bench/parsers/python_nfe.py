"""Adapter para a PyNFe (TadaSoftware/PyNFe) — SEM API DE LEITURA.

Achado da investigação (consultado em 2026-12-10, só documentação,
sem execução):
- PyPI: ``pynfe`` 0.6.5 (fev. 2026), licença LGPL-3.0 —
  https://pypi.org/project/pynfe/
- A PyNFe é uma biblioteca de interface com os webservices da
  SEFAZ: montar a nota a partir de entidades, serializar para XML,
  assinar e transmitir. A API pública documentada é de emissão:
  ``pynfe.processamento.SerializacaoXML`` (exportar),
  ``Validacao``, ``ComunicacaoSefaz`` (precisa de certificado A1:
  ``ComunicacaoSefaz(uf, certificado, senha, homologacao)``) e
  ``AssinaturaA1``.
- A leitura de um XML existente NÃO está implementada: no código
  da própria lib, ``SerializacaoXML.importar(origem)`` levanta
  ``Exception('Metodo nao implementado')`` — "Cria as instancias
  do PyNFe a partir de arquivos XML no formato padrao da SEFAZ",
  mas o método não foi implementado.

Por isso este adapter NÃO inventa uma chamada à PyNFe nem usa
outra lib para ler o XML por baixo do pano (isso seria medir o
baseline e atribuir o resultado à PyNFe). Em vez disso, ``parse()``
levanta um ``RuntimeError`` legível: o runner regista o parser
como erro (``ok=False``) e o benchmark documenta o facto — a
PyNFe, na versão investigada, não serve para ler NF-e, só para
emitir/transmitir.

Se uma versão futura da PyNFe implementar ``importar()``, este
adapter é o sítio para o ligar: basta trocar o ``raise`` abaixo
pela chamada real e mapear os objetos resultantes (``NotaFiscal``,
``Emitente``, ``Cliente``) para os 12 campos-padrão.
"""

from pathlib import Path

from ..base import NFeParser

try:
    import pynfe  # noqa: F401  (só para provar que a lib existe)

    LIB_AVAILABLE = True
    _IMPORT_ERROR = None
except ImportError as _exc:  # a lib não está instalada
    LIB_AVAILABLE = False
    _IMPORT_ERROR = _exc


class PythonNFeParser(NFeParser):
    name = "python-nfe (PyNFe)"
    install_hint = "pip install pynfe>=0.6.5"

    def parse(self, xml_path: Path) -> dict:
        if not LIB_AVAILABLE:
            raise RuntimeError(
                "PyNFe (pynfe) não instalada. Instale com: "
                "pip install pynfe>=0.6.5 "
                f"(erro de importação original: {_IMPORT_ERROR})"
            )
        raise RuntimeError(
            "PyNFe 0.6.5 não expõe API pública de leitura de XML de "
            "NF-e: SerializacaoXML.importar() levanta "
            "Exception('Metodo nao implementado'). A lib é de emissão "
            "e transmissão (precisa de certificado A1 para falar com "
            "a SEFAZ) e não devolve os 12 campos-padrão a partir de "
            "um XML existente. Ver docs/ROADMAP-FASE1.md."
        )
