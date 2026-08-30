"""Valida o ambiente antes de gerar o executável."""

import ctypes
import os
import sys
from pathlib import Path


def preparar_tcl() -> None:
    if os.name != "nt":
        return

    dll = Path(sys.base_prefix) / "DLLs" / "tcl86t.dll"
    if dll.is_file():
        biblioteca = ctypes.WinDLL(str(dll))
        biblioteca.Tcl_FindExecutable.argtypes = [ctypes.c_char_p]
        biblioteca.Tcl_FindExecutable(sys.executable.encode("utf-8"))


def verificar() -> None:
    erros = []

    try:
        import boto3  # noqa: F401
    except Exception as erro:
        erros.append(f"boto3 indisponível: {erro}")

    try:
        preparar_tcl()
        import tkinter as tk

        interpretador = tk.Tcl()
        interpretador.eval("info patchlevel")
    except Exception as erro:
        erros.append(f"Tkinter/Tcl indisponível: {erro}")

    try:
        import PyInstaller  # noqa: F401
    except Exception as erro:
        erros.append(f"PyInstaller indisponível: {erro}")

    if erros:
        print("O ambiente Python ainda não está pronto para gerar o executável:")
        for erro in erros:
            print(f"- {erro}")
        print("\nRepare ou reinstale o Python com a opção Tcl/Tk marcada e execute novamente.")
        raise SystemExit(1)

    print(f"Ambiente validado com Python {sys.version.split()[0]}.")


if __name__ == "__main__":
    verificar()
