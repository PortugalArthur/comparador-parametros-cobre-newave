"""Inicializa os três atalhos do comparador no Windows."""

import importlib
import os
from pathlib import Path
import runpy
import sys

MODULOS = {
    "comparador.executar",
    "geradores.consolidar_vazoes_incrementais_e_lags",
    "geradores.converter_qincr_newave",
}
DEPENDENCIAS = {
    "pyarrow": "pyarrow>=14",
    "duckdb": "duckdb>=1.0",
    "numpy": "numpy>=1.24",
    "polars": "polars[rtcompat]>=1.32",
}


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in MODULOS:
        raise SystemExit("Abra um dos três atalhos do comparador.")

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from infraestrutura.preparar_ambiente import PYTHON_PORTATIL, garantir_dependencias

    if PYTHON_PORTATIL:
        pasta_tcl = Path(sys.executable).resolve().parent / "tcl"
        for variavel, arquivo in (("TCL_LIBRARY", "init.tcl"), ("TK_LIBRARY", "tk.tcl")):
            biblioteca = next(pasta_tcl.glob(f"*/{arquivo}"), None)
            if biblioteca is None:
                raise SystemExit("A pasta _python está incompleta. Extraia todo o ZIP portátil.")
            os.environ[variavel] = str(biblioteca.parent)

    import tkinter

    modulo = sys.argv.pop(1)
    garantir_dependencias(DEPENDENCIAS)
    if sys.argv[1:] == ["--verificar-ambiente"]:
        janela = tkinter.Tk()
        janela.withdraw()
        janela.destroy()
        importlib.import_module(modulo)
        print(f"{modulo}: Python {sys.version.split()[0]} e Tcl/Tk disponíveis")
        return
    runpy.run_module(modulo, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main()
