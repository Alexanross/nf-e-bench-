"""Adapter para a nfelib (erpbrasil/akretion).

Fonte da API (consultada em 2026-12-10, só documentação, sem
execução):
- PyPI: ``nfelib`` 3.4.0 — https://pypi.org/project/nfelib/
- README da nfelib (GitHub akretion/nfelib):

    >>> from nfelib.nfe.bindings.v4_0.proc_nfe_v4_00 import NfeProc
    >>> nfe_proc = NfeProc.from_path(".../NFe....xml")  # from_xml(xml) também existe
    >>> nfe_proc.NFe.infNFe.emit.CNPJ
    '59594315000157'

    >>> # Parse de um CT-e:
    >>> from nfelib.cte.bindings.v4_0.cte_v4_00 import Cte
    >>> cte = Cte.from_path("nfelib/cte/samples/v4_0/43120178408960000182570010000000041000000047-cte.xml")
    >>> cte.to_xml()

Só a leitura precisa de certificado: assinar e transmitir exigem
certificado A1 (extras ``nfelib[sign]`` / ``nfelib[soap]``), mas o
parse de um XML local não precisa de certificado nem de
configuração — por isso este adapter funciona só com a instalação
base (``pip install nfelib``).

Notas de compatibilidade (por verificar por execução):
- Os bindings são gerados a partir dos XSD oficiais (xsdata); os
  valores podem vir como ``str``, ``int``, ``Decimal`` ou
  ``datetime`` — por isso tudo é normalizado aqui para os tipos do
  ground truth (strings para número/série/data, ``float`` para
  valores, ``int`` para a quantidade de itens).
- Os XMLs de exemplo do benchmark são NF-e 4.00 com raiz
  ``<nfeProc>``; se o ficheiro tiver raiz ``<NFe>`` nua, o adapter
  tenta a classe ``Nfe`` diretamente.
- A validação contra o XSD (``validate_xml()``) NÃO é feita aqui:
  o benchmark mede a leitura, e os XMLs sintéticos do dataset são
  mínimos (sem ``enderEmit``, ``transp`` etc.).
- A NFC-e (modelo 65) usa o mesmo leiaute da NF-e e os mesmos
  bindings ``NfeProc``/``Nfe`` — a nfelib trata "NF-e / NFC-e"
  como um só documento. A distinção é feita aqui pelo campo
  ``ide/mod`` (65 = NFC-e), tal como no baseline.
- CT-e: a API documentada é ``Cte.from_path`` sobre um ficheiro
  com raiz ``<CTe>`` nua (é o formato do ficheiro de exemplo da
  própria nfelib). NÃO há binding ``CteProc`` documentado no
  README da nfelib — por isso ficheiros com raiz ``<cteProc>``
  (CT-e + protocolo de autorização) levantam um erro legível
  neste adapter, em vez de se inventar uma chamada. As amostras
  de CT-e do dataset usam raiz ``<CTe>`` nua por essa razão; o
  baseline (ElementTree) lê as duas raízes.
- Nomes de atributos dos bindings de CT-e (``infCte.ide.nCT``,
  ``infCte.vPrest.vTPrest``, ``infCte.vPrest.Comp`` etc.) seguem
  os nomes dos elementos do XSD, como no adapter de NF-e — mas
  NÃO foram confirmados por execução, porque os bindings são
  gerados e os nomes exatos (p. ex. ``infNFeSupl`` na NF-e ou
  ``infCTeNorm`` no CT-e) podem variar. Os acessos usam
  ``getattr`` com fallback para None onde há dúvida.
"""

import xml.etree.ElementTree as ET
from pathlib import Path

from ..base import NFeParser

try:
    from nfelib.nfe.bindings.v4_0.proc_nfe_v4_00 import NfeProc
    from nfelib.nfe.bindings.v4_0.nfe_v4_00 import Nfe
    from nfelib.cte.bindings.v4_0.cte_v4_00 import Cte

    LIB_AVAILABLE = True
    _IMPORT_ERROR = None
except ImportError as _exc:  # a lib não está instalada
    NfeProc = None
    Nfe = None
    Cte = None
    LIB_AVAILABLE = False
    _IMPORT_ERROR = _exc


def _text(value):
    """Normaliza um valor do binding para str (ou None)."""
    if value is None:
        return None
    if hasattr(value, "value"):  # enums xsdata, ex.: UF
        value = value.value
    return str(value)


def _number(value):
    """Normaliza um valor numérico do binding para float (ou None)."""
    if value is None:
        return None
    if hasattr(value, "value"):
        value = value.value
    return float(value)


def _date(value):
    """Normaliza uma data do binding para str ISO (ou None)."""
    if value is None:
        return None
    if hasattr(value, "isoformat"):  # datetime / date do xsdata
        return value.isoformat()
    return str(value)


def _detect_tipo(xml_path: Path) -> str:
    """Deteta o tipo de documento por leitura rápida da raiz (stdlib).

    Devolve "CT-e" quando a raiz é <CTe> ou <cteProc>, e "NF-e"
    nos outros casos (a distinção NF-e/NFC-e é feita depois, pelo
    campo ide/mod). Se o XML não der para ler, assume NF-e e deixa
    o parse dos bindings levantar o erro.
    """
    try:
        root = ET.parse(xml_path).getroot()
    except Exception:
        return "NF-e"
    tag = root.tag.split("}", 1)[-1]
    if tag in ("CTe", "cteProc") or root.find(".//{*}infCte") is not None:
        return "CT-e"
    return "NF-e"


def _sem_infnfe_supl(xml_path: Path) -> Path:
    """Devolve um ficheiro temporário igual ao XML, sem <infNFeSupl>.

    A nfelib não aceita esse elemento nos bindings v4.0; removê-lo
    só afeta o parse da lib — o QR Code continua disponível no
    ficheiro original e é lido por ElementTree em _parse_nfe().
    """
    import tempfile

    tree = ET.parse(xml_path)
    root = tree.getroot()
    for elem in root.iter():
        for child in list(elem):
            if child.tag.split("}", 1)[-1] == "infNFeSupl":
                elem.remove(child)
    tmp = tempfile.NamedTemporaryFile(
        suffix=".xml", delete=False, mode="wb"
    )
    tree.write(tmp, encoding="utf-8", xml_declaration=True)
    tmp.close()
    return Path(tmp.name)


class NFeLibParser(NFeParser):
    name = "nfelib"
    install_hint = "pip install nfelib>=3.4.0"

    def parse(self, xml_path: Path) -> dict:
        if not LIB_AVAILABLE:
            raise RuntimeError(
                "nfelib não instalada. Instale com: "
                "pip install nfelib>=3.4.0 "
                f"(erro de importação original: {_IMPORT_ERROR})"
            )

        if _detect_tipo(xml_path) == "CT-e":
            return self._parse_cte(xml_path)
        return self._parse_nfe(xml_path)

    # -- NF-e (modelo 55) e NFC-e (modelo 65) --------------------

    def _parse_nfe(self, xml_path: Path) -> dict:
        # nfeProc (caso normal) ou NFe nua (fallback).
        # A NFC-e traz <infNFeSupl> (QR Code), que os bindings da
        # nfelib rejeitam ("Unknown property ... infNFeSupl"): nesse
        # caso volta-se a tentar com uma cópia temporária do XML sem
        # esse elemento (o QR Code continua a ser lido do original,
        # em campos_extra, por ElementTree).
        try:
            proc = NfeProc.from_path(str(xml_path))
            inf_nfe = proc.NFe.infNFe
        except Exception as exc:
            if "infNFeSupl" in str(exc):
                proc = NfeProc.from_path(
                    str(_sem_infnfe_supl(xml_path))
                )
                inf_nfe = proc.NFe.infNFe
            else:
                nfe = Nfe.from_path(str(xml_path))
                inf_nfe = nfe.infNFe

        if inf_nfe is None:
            raise RuntimeError(
                f"nfelib não encontrou <infNFe> em {xml_path.name}"
            )

        ide = getattr(inf_nfe, "ide", None)
        emit = getattr(inf_nfe, "emit", None)
        dest = getattr(inf_nfe, "dest", None)
        total = getattr(inf_nfe, "total", None)
        icms_tot = getattr(total, "ICMSTot", None) if total is not None else None
        det_list = getattr(inf_nfe, "det", None) or []
        supl = getattr(inf_nfe, "infNFeSupl", None)

        def _field(obj, attr):
            return getattr(obj, attr, None) if obj is not None else None

        modelo = _text(_field(ide, "mod"))
        documento_tipo = "NFC-e" if modelo == "65" else "NF-e"

        campos_extra = {
            "modelo": modelo,
            "indFinal": _text(_field(ide, "indFinal")),
            "idDest": _text(_field(ide, "idDest")),
        }
        if supl is not None:
            campos_extra["qrCode"] = _text(_field(supl, "qrCode"))
            campos_extra["urlChave"] = _text(_field(supl, "urlChave"))

        return {
            "chave_acesso": (
                _text(getattr(inf_nfe, "Id", None)).replace("NFe", "")
                if getattr(inf_nfe, "Id", None) is not None
                else None
            ),
            "numero_nfe": _text(_field(ide, "nNF")),
            "serie": _text(_field(ide, "serie")),
            "data_emissao": _date(_field(ide, "dhEmi"))
            or _date(_field(ide, "dEmi")),
            "cnpj_emitente": _text(_field(emit, "CNPJ")),
            "nome_emitente": _text(_field(emit, "xNome")),
            "cpf_destinatario": _text(_field(dest, "CPF")),
            "cnpj_destinatario": _text(_field(dest, "CNPJ")),
            "nome_destinatario": _text(_field(dest, "xNome")),
            "quantidade_itens": len(det_list),
            "valor_produtos": _number(_field(icms_tot, "vProd"))
            if _field(icms_tot, "vProd") is not None
            else 0.0,
            "valor_total": _number(_field(icms_tot, "vNF"))
            if _field(icms_tot, "vNF") is not None
            else 0.0,
            "documento_tipo": documento_tipo,
            "campos_extra": campos_extra,
        }

    # -- CT-e (modelo 57, leiaute 4.00) ---------------------------

    def _parse_cte(self, xml_path: Path) -> dict:
        # A API documentada cobre <CTe> nu. Ficheiros <cteProc>
        # (documento + protocolo) não têm binding documentado.
        root = ET.parse(xml_path).getroot()
        tag = root.tag.split("}", 1)[-1]
        if tag == "cteProc":
            raise RuntimeError(
                "nfelib: ficheiro <cteProc> (CT-e com protocolo de "
                "autorização) sem binding documentado — a API pública "
                "da nfelib só cobre <CTe> nu via Cte.from_path(). "
                "Ver docs/ROADMAP-FASE2.md."
            )

        cte = Cte.from_path(str(xml_path))
        inf_cte = getattr(cte, "infCte", None)
        if inf_cte is None:
            raise RuntimeError(
                f"nfelib não encontrou <infCte> em {xml_path.name}"
            )

        ide = getattr(inf_cte, "ide", None)
        emit = getattr(inf_cte, "emit", None)
        rem = getattr(inf_cte, "rem", None)
        dest = getattr(inf_cte, "dest", None)
        vprest = getattr(inf_cte, "vPrest", None)
        inf_norm = getattr(inf_cte, "infCTeNorm", None)
        inf_carga = getattr(inf_norm, "infCarga", None) if inf_norm is not None else None

        def _field(obj, attr):
            return getattr(obj, attr, None) if obj is not None else None

        # Tomador: <toma3><toma> ou <toma4><toma>.
        toma = None
        toma3 = _field(ide, "toma3")
        toma4 = _field(ide, "toma4")
        if toma3 is not None:
            toma = _text(_field(toma3, "toma"))
        elif toma4 is not None:
            toma = _text(_field(toma4, "toma"))

        componentes = []
        # O atributo-lista é "comp" (minúsculo); "Comp" é a classe
        # do elemento, e iterá-la dá "'type' object is not iterable".
        comps = _field(vprest, "comp")
        if comps:
            for comp in comps:
                componentes.append({
                    "xNome": _text(_field(comp, "xNome")),
                    "vComp": _number(_field(comp, "vComp")),
                })

        quantidades_carga = []
        inf_qs = _field(inf_carga, "infQ")
        if inf_qs:
            for inf_q in inf_qs:
                quantidades_carga.append({
                    "qCarga": _text(_field(inf_q, "qCarga")),
                    "cUnid": _text(_field(inf_q, "cUnid")),
                })

        campos_extra = {
            "modelo": _text(_field(ide, "mod")),
            "cfop": _text(_field(ide, "CFOP")),
            "natOp": _text(_field(ide, "natOp")),
            "modal": _text(_field(ide, "modal")),
            "tpCTe": _text(_field(ide, "tpCTe")),
            "toma": toma,
            "cnpj_remetente": _text(_field(rem, "CNPJ")),
            "cpf_remetente": _text(_field(rem, "CPF")),
            "nome_remetente": _text(_field(rem, "xNome")),
            "cMunIni": _text(_field(ide, "cMunIni")),
            "UFIni": _text(_field(ide, "UFIni")),
            "cMunFim": _text(_field(ide, "cMunFim")),
            "UFFim": _text(_field(ide, "UFFim")),
            "vRec": _number(_field(vprest, "vRec")),
            "componentes": componentes,
            "vCarga": _number(_field(inf_carga, "vCarga")),
            "proPred": _text(_field(inf_carga, "proPred")),
            "quantidades_carga": quantidades_carga,
        }

        return {
            "chave_acesso": (
                _text(getattr(inf_cte, "Id", None)).replace("CTe", "")
                if getattr(inf_cte, "Id", None) is not None
                else None
            ),
            # Nome do campo mantido por compatibilidade: é o nCT.
            "numero_nfe": _text(_field(ide, "nCT")),
            "serie": _text(_field(ide, "serie")),
            "data_emissao": _date(_field(ide, "dhEmi"))
            or _date(_field(ide, "dEmi")),
            "cnpj_emitente": _text(_field(emit, "CNPJ")),
            "nome_emitente": _text(_field(emit, "xNome")),
            "cpf_destinatario": _text(_field(dest, "CPF")),
            "cnpj_destinatario": _text(_field(dest, "CNPJ")),
            "nome_destinatario": _text(_field(dest, "xNome")),
            # Sem correspondência no CT-e (ver base.py).
            "quantidade_itens": None,
            "valor_produtos": None,
            "valor_total": _number(_field(vprest, "vTPrest"))
            if _field(vprest, "vTPrest") is not None
            else 0.0,
            "documento_tipo": "CT-e",
            "campos_extra": campos_extra,
        }
