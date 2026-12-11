import json
import time
from pathlib import Path
from .baseline import BaselineParser

def get_parsers():
    """Devolve os parsers disponíveis nesta instalação.

    O baseline (ElementTree puro) está sempre disponível. Cada
    adapter de terceiros só é incluído quando a lib correspondente
    está instalada — o import é feito dentro de try/except e a
    ausência da lib não quebra o runner. Quando a lib está
    instalada mas não consegue ler o XML (ex.: PyNFe e
    erpbrasil.edoc, que não têm API pública de leitura), o
    ``parse()`` do adapter levanta um erro legível e o runner
    regista esse parser como ``ok=False`` nessa amostra.
    """
    parsers = [BaselineParser()]

    try:
        from .parsers import nfelib as _nfelib

        if _nfelib.LIB_AVAILABLE:
            parsers.append(_nfelib.NFeLibParser())
    except ImportError:
        pass

    try:
        from .parsers import python_nfe as _pynfe

        if _pynfe.LIB_AVAILABLE:
            parsers.append(_pynfe.PythonNFeParser())
    except ImportError:
        pass

    try:
        from .parsers import erpbrasil_edoc as _edoc

        if _edoc.LIB_AVAILABLE:
            parsers.append(_edoc.ErpbrasilEdocParser())
    except ImportError:
        pass

    return parsers

def run_benchmark():
    samples_dir = Path("data/samples")
    results_dir = Path("results")
    results_dir.mkdir(exist_ok=True)

    xml_files = sorted(list(samples_dir.glob("*.xml")))
    if not xml_files:
        print("⚠️ Nenhuma amostra XML encontrada em data/samples/")
        return

    parsers = get_parsers()
    all_results = []

    for xml_path in xml_files:
        print(f"📄 Testando amostra: {xml_path.name}")
        
        # Carrega ground truth se existir
        gt_path = xml_path.with_suffix(".json")
        ground_truth = {}
        if gt_path.exists():
            with open(gt_path, "r", encoding="utf-8") as f:
                ground_truth = json.load(f)

        for parser in parsers:
            print(f"  ⚡ Rodando parser: {parser.name}")
            
            # Medição de tempo (média de repetições)
            times = []
            parsed_data = None
            error_msg = None
            ok = True

            for _ in range(5):
                start = time.perf_counter()
                try:
                    parsed_data = parser.parse(xml_path)
                except Exception as e:
                    ok = False
                    error_msg = str(e)
                    parsed_data = {}
                end = time.perf_counter()
                times.append((end - start) * 1000) # em milissegundos

            elapsed_ms = sorted(times)[len(times) // 2] # mediana

            # Cálculo de acurácia básica baseada no ground truth.
            # Regras (Fase 2, para CT-e/NFC-e):
            # - campos do ground truth com valor None são "não
            #   aplicáveis" a esse tipo de documento (ex.: CT-e não
            #   tem quantidade_itens nem valor_produtos; NFC-e sem
            #   consumidor não tem CPF/CNPJ do destinatário) e são
            #   ignorados — não contam como erro nem como acerto;
            # - "documento_tipo" e "campos_extra" não entram na
            #   acurácia: o tipo é verificado à parte (tipo_ok).
            missing_fields = []
            wrong_fields = []
            # Um parser que falhou (ok=False) não acertou nada: a
            # acurácia é 0.0, não 1.0. Antes, o valor inicial 1.0
            # sobrevivia quando o parse falhava, e parsers com erro
            # apareciam com "100% de acurácia" no relatório.
            accuracy = 0.0 if not ok else 1.0

            if ok and ground_truth:
                matches = 0
                total = 0
                for key, expected in ground_truth.items():
                    if key in ("documento_tipo", "campos_extra"):
                        continue
                    if expected is None:
                        continue
                    total += 1
                    val = parsed_data.get(key)
                    if val is None:
                        missing_fields.append(key)
                    elif val != expected:
                        wrong_fields.append(key)
                    else:
                        matches += 1
                accuracy = matches / total if total > 0 else 1.0

            documento_tipo = None
            tipo_ok = None
            if ok and parsed_data:
                documento_tipo = parsed_data.get("documento_tipo")
                if "documento_tipo" in ground_truth:
                    tipo_ok = documento_tipo == ground_truth["documento_tipo"]
            if documento_tipo is None:
                # Sem parse válido, o tipo fica por determinar; o
                # registo usa o do ground truth só como referência.
                documento_tipo = ground_truth.get("documento_tipo")

            all_results.append({
                "parser": parser.name,
                "sample": xml_path.name,
                "documento_tipo": documento_tipo,
                "tipo_ok": tipo_ok,
                "ok": ok,
                "error": error_msg,
                "accuracy": accuracy,
                "elapsed_ms": elapsed_ms,
                "missing_fields": missing_fields,
                "wrong_fields": wrong_fields
            })

    output_file = results_dir / "results.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Benchmark concluído! Resultados salvos em {output_file}")

if __name__ == "__main__":
    run_benchmark()
