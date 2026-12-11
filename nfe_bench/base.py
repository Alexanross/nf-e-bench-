from abc import ABC, abstractmethod
from pathlib import Path

# Tipos de documento suportados pelo benchmark (campo
# ``documento_tipo`` devolvido por ``parse()``).
DOCUMENTO_NFE = "NF-e"
DOCUMENTO_NFCE = "NFC-e"
DOCUMENTO_CTE = "CT-e"

# Os 12 campos-padrão, comuns a todos os tipos de documento.
CAMPOS_PADRAO = (
    "chave_acesso",
    "numero_nfe",
    "serie",
    "data_emissao",
    "cnpj_emitente",
    "nome_emitente",
    "cpf_destinatario",
    "cnpj_destinatario",
    "nome_destinatario",
    "quantidade_itens",
    "valor_produtos",
    "valor_total",
)


class NFeParser(ABC):
    """Interface base que todo parser de NF-e/NFC-e/CT-e deve implementar.

    Cada parser devolve um dicionário com os 12 campos-padrão, mais
    dois campos de metadados:

    - ``documento_tipo``: "NF-e" (modelo 55), "NFC-e" (modelo 65)
      ou "CT-e" (modelo 57).
    - ``campos_extra``: dict com os campos próprios de cada tipo de
      documento, que não cabem nos 12 campos-padrão (ver abaixo).
      O runner NÃO usa ``campos_extra`` no cálculo da acurácia.

    Mapeamento NF-e (modelo 55) e NFC-e (modelo 65)
    -----------------------------------------------
    A NFC-e usa o mesmo leiaute da NF-e; o que a distingue é
    ``ide/mod = 65`` (NF-e: 55), a venda ao consumidor final no
    balcão, o destinatário opcional e o grupo ``infNFeSupl``
    (QR Code + ``urlChave``). O mapeamento é 1:1 com a NF-e:

    - chave_acesso  <- infNFe@Id (sem o prefixo "NFe")
    - numero_nfe    <- ide/nNF
    - serie         <- ide/serie
    - data_emissao  <- ide/dhEmi (ou ide/dEmi)
    - cnpj_emitente / nome_emitente <- emit/CNPJ, emit/xNome
    - cpf/cnpj/nome_destinatario    <- dest/CPF, dest/CNPJ, dest/xNome
      (ausente = None quando a NFC-e não identifica o consumidor)
    - quantidade_itens <- número de <det>
    - valor_produtos   <- total/ICMSTot/vProd
    - valor_total      <- total/ICMSTot/vNF
    - campos_extra: {"modelo": "55" ou "65", "indFinal": ...,
      "idDest": ..., "qrCode": ..., "urlChave": ...}
      (qrCode/urlChave só existem na NFC-e)

    Mapeamento CT-e (modelo 57, leiaute 4.00)
    -----------------------------------------
    O CT-e documenta uma prestação de serviço de transporte, não
    uma venda de mercadorias — por isso nem todos os campos têm
    correspondência direta. Fontes: exemplo real de XML CT-e 4.00
    (chave 42231019953889000400570010000001301002505340) e
    documentação da API TF Fiscal de CT-e (modelo 57, leiaute 4.00).

    - chave_acesso  <- infCte@Id (sem o prefixo "CTe")
    - numero_nfe    <- ide/nCT (o nome do campo é mantido por
      compatibilidade com o formato de resultados; é o número do
      CT-e, não de uma NF-e)
    - serie         <- ide/serie
    - data_emissao  <- ide/dhEmi
    - cnpj_emitente / nome_emitente <- emit/CNPJ, emit/xNome
      (o emitente do CT-e é a transportadora)
    - cpf/cnpj/nome_destinatario    <- dest/CPF, dest/CNPJ, dest/xNome
      (o destinatário da carga; o remetente NÃO vai para aqui —
      vai para ``campos_extra``, ver abaixo)
    - quantidade_itens <- None (o CT-e não tem itens de venda;
      tem infCarga/infQ, quantidades da carga, que vão para
      ``campos_extra``). O runner ignora campos do ground truth
      com valor None — não conta como erro nem como acerto.
    - valor_produtos   <- None (o CT-e não tem vProd; os valores
      da prestação estão em vPrest, com os componentes em
      vPrest/Comp — ver ``campos_extra``)
    - valor_total      <- vPrest/vTPrest
    - campos_extra: {"modelo": "57", "cfop": ide/CFOP,
      "natOp": ide/natOp, "modal": ide/modal, "tpCTe": ide/tpCTe,
      "toma": ide/toma3/toma (ou ide/toma4/toma),
      "cnpj_remetente": rem/CNPJ, "cpf_remetente": rem/CPF,
      "nome_remetente": rem/xNome, "cMunIni": ..., "UFIni": ...,
      "cMunFim": ..., "UFFim": ..., "vRec": vPrest/vRec,
      "componentes": [{"xNome": ..., "vComp": ...}, ...],
      "vCarga": infCTeNorm/infCarga/vCarga,
      "proPred": infCTeNorm/infCarga/proPred,
      "quantidades_carga": [{"qCarga": ..., "cUnid": ...}, ...]}

    Nota: o CT-e OS (modelo 67) NÃO está coberto — tem raiz e
    estrutura próprias (infCte OS) e fica fora desta fase.
    """

    name: str = "base"
    install_hint: str = ""

    @abstractmethod
    def parse(self, xml_path: Path) -> dict:
        """
        Lê o arquivo XML e retorna um dicionário padronizado com os campos:
        - chave_acesso
        - numero_nfe
        - serie
        - data_emissao
        - cnpj_emitente
        - nome_emitente
        - cpf_destinatario
        - cnpj_destinatario
        - nome_destinatario
        - quantidade_itens
        - valor_produtos
        - valor_total
        - documento_tipo ("NF-e", "NFC-e" ou "CT-e")
        - campos_extra (dict com os campos próprios do tipo de documento)
        """
        pass
