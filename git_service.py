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
def obter_remoto(caminho):
    try:
        return executar_git(
            caminho,
            "remote",
            "get-url",
            "origin",
        )

    except RuntimeError:
        return ""


def configurar_remoto(caminho, url):
    url = url.strip()

    if not url:
        raise ValueError(
            "Digite a URL do repositório no GitHub."
        )

    remoto_atual = obter_remoto(caminho)

    if remoto_atual:
        return executar_git(
            caminho,
            "remote",
            "set-url",
            "origin",
            url,
        )

    return executar_git(
        caminho,
        "remote",
        "add",
        "origin",
        url,
    )


def enviar_para_remoto(caminho):
    remoto = obter_remoto(caminho)

    if not remoto:
        raise ValueError(
            "Configure o repositório remoto antes de enviar."
        )

    branch = obter_branch_atual(caminho)

    if branch in ("", "Sem commits", "Indisponível"):
        raise ValueError(
            "Crie pelo menos um commit antes de enviar ao GitHub."
        )

    return executar_git(
        caminho,
        "push",
        "--set-upstream",
        "origin",
        branch,
    )
