import xml.etree.ElementTree as ET
from pathlib import Path
from .base import NFeParser

class BaselineParser(NFeParser):
    name = "manual-xml (baseline)"
    install_hint = "built-in (ElementTree)"

    def parse(self, xml_path: Path) -> dict:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        # Remove namespace se houver para facilitar a busca
        for elem in root.iter():
            if '}' in elem.tag:
                elem.tag = elem.tag.split('}', 1)[1]

        # Detecção do tipo de documento: CT-e tem <infCte> (raiz
        # <CTe> nua ou <cteProc>); NF-e/NFC-e têm <infNFe> e
        # distinguem-se por ide/mod (55 = NF-e, 65 = NFC-e).
        if root.find(".//infCte") is not None:
            return self._parse_cte(root)
        return self._parse_nfe(root)

    # -- NF-e (modelo 55) e NFC-e (modelo 65) --------------------

    def _parse_nfe(self, root) -> dict:
        inf_nfe = root.find(".//infNFe")
        ide = root.find(".//ide")
        emit = root.find(".//emit")
        dest = root.find(".//dest")
        tot = root.find(".//ICMSTot")
        supl = root.find(".//infNFeSupl")

        det_list = root.findall(".//det")

        def get_text(el, path):
            found = el.find(path) if el is not None else None
            return found.text if found is not None else None

        modelo = get_text(ide, "mod")
        documento_tipo = "NFC-e" if modelo == "65" else "NF-e"

        campos_extra = {
            "modelo": modelo,
            "indFinal": get_text(ide, "indFinal"),
            "idDest": get_text(ide, "idDest"),
        }
        if supl is not None:
            campos_extra["qrCode"] = get_text(supl, "qrCode")
            campos_extra["urlChave"] = get_text(supl, "urlChave")

        return {
            "chave_acesso": inf_nfe.attrib.get("Id", "").replace("NFe", "") if inf_nfe is not None else None,
            "numero_nfe": get_text(ide, "nNF"),
            "serie": get_text(ide, "serie"),
            "data_emissao": get_text(ide, "dhEmi") or get_text(ide, "dEmi"),
            "cnpj_emitente": get_text(emit, "CNPJ"),
            "nome_emitente": get_text(emit, "xNome"),
            "cpf_destinatario": get_text(dest, "CPF"),
            "cnpj_destinatario": get_text(dest, "CNPJ"),
            "nome_destinatario": get_text(dest, "xNome"),
            "quantidade_itens": len(det_list) if det_list else 0,
            "valor_produtos": float(get_text(tot, "vProd")) if get_text(tot, "vProd") else 0.0,
            "valor_total": float(get_text(tot, "vNF")) if get_text(tot, "vNF") else 0.0,
            "documento_tipo": documento_tipo,
            "campos_extra": campos_extra,
        }

    # -- CT-e (modelo 57, leiaute 4.00) ---------------------------

    def _parse_cte(self, root) -> dict:
        inf_cte = root.find(".//infCte")
        ide = root.find(".//ide")
        emit = root.find(".//emit")
        rem = root.find(".//rem")
        dest = root.find(".//dest")
        vprest = root.find(".//vPrest")
        inf_carga = root.find(".//infCarga")

        def get_text(el, path):
            found = el.find(path) if el is not None else None
            return found.text if found is not None else None

        # Tomador do serviço: <toma3><toma> ou <toma4><toma>.
        toma = get_text(ide, "toma3/toma") if ide is not None else None
        if toma is None:
            toma = get_text(ide, "toma4/toma") if ide is not None else None

        componentes = []
        if vprest is not None:
            for comp in vprest.findall("Comp"):
                componentes.append({
                    "xNome": get_text(comp, "xNome"),
                    "vComp": float(get_text(comp, "vComp"))
                    if get_text(comp, "vComp") else None,
                })

        quantidades_carga = []
        if inf_carga is not None:
            for inf_q in inf_carga.findall("infQ"):
                quantidades_carga.append({
                    "qCarga": get_text(inf_q, "qCarga"),
                    "cUnid": get_text(inf_q, "cUnid"),
                })

        campos_extra = {
            "modelo": get_text(ide, "mod"),
            "cfop": get_text(ide, "CFOP"),
            "natOp": get_text(ide, "natOp"),
            "modal": get_text(ide, "modal"),
            "tpCTe": get_text(ide, "tpCTe"),
            "toma": toma,
            "cnpj_remetente": get_text(rem, "CNPJ"),
            "cpf_remetente": get_text(rem, "CPF"),
            "nome_remetente": get_text(rem, "xNome"),
            "cMunIni": get_text(ide, "cMunIni"),
            "UFIni": get_text(ide, "UFIni"),
            "cMunFim": get_text(ide, "cMunFim"),
            "UFFim": get_text(ide, "UFFim"),
            "vRec": float(get_text(vprest, "vRec"))
            if get_text(vprest, "vRec") else None,
            "componentes": componentes,
            "vCarga": float(get_text(inf_carga, "vCarga"))
            if get_text(inf_carga, "vCarga") else None,
            "proPred": get_text(inf_carga, "proPred"),
            "quantidades_carga": quantidades_carga,
        }

        return {
            "chave_acesso": inf_cte.attrib.get("Id", "").replace("CTe", "") if inf_cte is not None else None,
            # O campo chama-se numero_nfe por compatibilidade com o
            # formato de resultados; aqui é o número do CT-e (nCT).
            "numero_nfe": get_text(ide, "nCT"),
            "serie": get_text(ide, "serie"),
            "data_emissao": get_text(ide, "dhEmi") or get_text(ide, "dEmi"),
            "cnpj_emitente": get_text(emit, "CNPJ"),
            "nome_emitente": get_text(emit, "xNome"),
            "cpf_destinatario": get_text(dest, "CPF"),
            "cnpj_destinatario": get_text(dest, "CNPJ"),
            "nome_destinatario": get_text(dest, "xNome"),
            # Sem correspondência no CT-e (não há itens de venda
            # nem vProd): None. O runner ignora campos do ground
            # truth com valor None — não contam como erro.
            "quantidade_itens": None,
            "valor_produtos": None,
            "valor_total": float(get_text(vprest, "vTPrest")) if get_text(vprest, "vTPrest") else 0.0,
            "documento_tipo": "CT-e",
            "campos_extra": campos_extra,
        }
