"""Adapter para a erpbrasil.edoc — SEM API DE LEITURA.

Achado da investigação (consultado em 2026-12-10, só documentação,
sem execução):
- PyPI: ``erpbrasil.edoc`` 3.3.3 (18 nov. 2026), licença MIT —
  https://pypi.org/project/erpbrasil.edoc/
- A lib é uma camada de transmissão de documentos fiscais para os
  webservices das SEFAZ/prefeituras: monta a mensagem, assina,
  envia, consulta e interpreta o retorno. A classe da NF-e é
  ``erpbrasil.edoc.nfe.NFe`` e o uso documentado é:

      from erpbrasil.assinatura.certificado import Certificado
      from erpbrasil.edoc.nfe import NFe
      from erpbrasil.transmissao import TransmissaoSOAP

      certificado = Certificado("certificado-a1.pfx", "senha")
      transmissao = TransmissaoSOAP(certificado, Session())
      nfe = NFe(transmissao, "35", versao="4.00", ambiente="2")

  Ou seja: só para instanciar a classe já é preciso um
  certificado digital A1 e uma transmissão SOAP configurada — e
  mesmo assim não há nenhum método documentado para ler um XML
  existente e extrair campos dele. As bindings da NF-e vêm
  embutidas no pacote (``erpbrasil.nfelib_legacy``), mas sem ponto
  de entrada público de parse.
- A própria nfelib descreve a erpbrasil.edoc como "the historical
  transmission library" e recomenda os adaptadores de
  ``nfelib.nfe.ws.edoc_legacy`` para quem precisa dela — ou seja,
  a leitura moderna passa pela nfelib, não por aqui.

Por isso este adapter NÃO instancia ``NFe`` (exigiria um ficheiro
de certificado que o benchmark não tem nem deve ter) e NÃO inventa
uma chamada de leitura. ``parse()`` levanta um ``RuntimeError``
legível: o runner regista o parser como erro (``ok=False``) e o
benchmark documenta o facto.
"""

from pathlib import Path

from ..base import NFeParser

try:
    from erpbrasil.edoc.nfe import NFe  # noqa: F401

    LIB_AVAILABLE = True
    _IMPORT_ERROR = None
except ImportError as _exc:  # a lib não está instalada
    NFe = None
    LIB_AVAILABLE = False
    _IMPORT_ERROR = _exc


class ErpbrasilEdocParser(NFeParser):
    name = "erpbrasil.edoc"
    install_hint = "pip install erpbrasil.edoc>=3.3.3"

    def parse(self, xml_path: Path) -> dict:
        if not LIB_AVAILABLE:
            raise RuntimeError(
                "erpbrasil.edoc não instalada. Instale com: "
                "pip install erpbrasil.edoc>=3.3.3 "
                f"(erro de importação original: {_IMPORT_ERROR})"
            )
        raise RuntimeError(
            "erpbrasil.edoc 3.3.3 não expõe API pública de leitura "
            "de XML de NF-e: é uma camada de transmissão e a classe "
            "erpbrasil.edoc.nfe.NFe exige TransmissaoSOAP + "
            "certificado digital A1 só para ser instanciada "
            "(NFe(transmissao, uf, versao, ambiente)). Não há "
            "método documentado que extraia os 12 campos-padrão de "
            "um XML existente. Ver docs/ROADMAP-FASE1.md."
        )
