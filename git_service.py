import subprocess
from pathlib import Path


def executar_git(caminho, *argumentos):
    comando = [
        "git",
        "-C",
        str(caminho),
        *argumentos,
    ]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if resultado.returncode != 0:
        mensagem = (
            resultado.stderr.strip()
            or resultado.stdout.strip()
            or "O Git não conseguiu executar a operação."
        )

        raise RuntimeError(mensagem)

    return resultado.stdout.strip()


def verificar_repositorio(caminho):
    return (Path(caminho) / ".git").is_dir()


def iniciar_repositorio(caminho):
    return executar_git(caminho, "init")


def obter_branch_atual(caminho):
    try:
        branch = executar_git(
            caminho,
            "branch",
            "--show-current",
        )

        if branch:
            return branch

        return "Sem commits"

    except RuntimeError:
        return "Indisponível"


def obter_arquivos_modificados(caminho):
    resultado = executar_git(
        caminho,
        "status",
        "--short",
    )

    if not resultado:
        return []

    return resultado.splitlines()


def obter_historico(caminho, quantidade=10):
    try:
        resultado = executar_git(
            caminho,
            "log",
            f"-{quantidade}",
            "--pretty=format:%h | %s | %an | %ad",
            "--date=short",
        )

        if not resultado:
            return []

        return resultado.splitlines()

    except RuntimeError:
        return []


def criar_commit(caminho, mensagem):
    mensagem = mensagem.strip()

    if not mensagem:
        raise ValueError(
            "Digite uma mensagem para o commit."
        )

    executar_git(caminho, "add", ".")

    return executar_git(
        caminho,
        "commit",
        "-m",
        mensagem,
    )
def criar_branch(caminho, nome):
    nome = nome.strip()

    if not nome:
        raise ValueError("Digite o nome da nova branch.")

    return executar_git(
        caminho,
        "switch",
        "-c",
        nome,
    )


def trocar_branch(caminho, nome):
    nome = nome.strip()

    if not nome:
        raise ValueError("Digite o nome da branch.")

    return executar_git(
        caminho,
        "switch",
        nome,
    )
def listar_branches(caminho):
    resultado = executar_git(
        caminho,
        "branch",
        "--format=%(refname:short)",
    )

    if not resultado:
        return []

    return [
        branch.strip()
        for branch in resultado.splitlines()
        if branch.strip()
    ]
def mesclar_branch(caminho, nome):
    nome = nome.strip()

    if not nome:
        raise ValueError(
            "Selecione uma branch para mesclar."
        )

    return executar_git(
        caminho,
        "merge",
        nome,
    )