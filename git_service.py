import os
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
        timeout=120,
        creationflags=(
            subprocess.CREATE_NO_WINDOW
            if os.name == "nt"
            else 0
        ),
    )

    if resultado.returncode != 0:
        mensagem = (
            resultado.stderr.strip()
            or resultado.stdout.strip()
            or "O Git não conseguiu executar a operação."
        )

        raise RuntimeError(mensagem)

    return resultado.stdout.strip()


def executar_git_externo(*argumentos, diretorio=None):
    resultado = subprocess.run(
        ["git", *argumentos],
        cwd=diretorio,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        creationflags=(
            subprocess.CREATE_NO_WINDOW
            if os.name == "nt"
            else 0
        ),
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


def buscar_atualizacoes(caminho):
    if not obter_remoto(caminho):
        raise ValueError(
            "Configure o repositório remoto antes de sincronizar."
        )

    return executar_git(caminho, "fetch", "--prune", "origin")


def obter_status_sincronizacao(caminho, atualizar=False):
    if not obter_remoto(caminho):
        return {
            "configurado": False,
            "adiante": 0,
            "atras": 0,
            "mensagem": "Remoto não configurado",
        }

    if atualizar:
        buscar_atualizacoes(caminho)

    try:
        upstream = executar_git(
            caminho,
            "rev-parse",
            "--abbrev-ref",
            "@{upstream}",
        )
    except RuntimeError:
        return {
            "configurado": True,
            "adiante": 0,
            "atras": 0,
            "mensagem": "Branch ainda não vinculada ao remoto",
        }

    contagem = executar_git(
        caminho,
        "rev-list",
        "--left-right",
        "--count",
        f"HEAD...{upstream}",
    ).split()

    adiante = int(contagem[0])
    atras = int(contagem[1])

    if adiante == 0 and atras == 0:
        mensagem = "Sincronizado com o GitHub"
    elif adiante and atras:
        mensagem = f"{adiante} para enviar e {atras} para baixar"
    elif adiante:
        mensagem = f"{adiante} commit(s) para enviar"
    else:
        mensagem = f"{atras} commit(s) para baixar"

    return {
        "configurado": True,
        "adiante": adiante,
        "atras": atras,
        "mensagem": mensagem,
    }


def baixar_do_remoto(caminho):
    if obter_arquivos_modificados(caminho):
        raise ValueError(
            "Crie um commit ou descarte as alterações antes de baixar."
        )

    if not obter_remoto(caminho):
        raise ValueError(
            "Configure o repositório remoto antes de baixar."
        )

    branch = obter_branch_atual(caminho)

    if branch in ("", "Sem commits", "Indisponível"):
        raise ValueError("Não foi possível identificar a branch atual.")

    buscar_atualizacoes(caminho)

    return executar_git(
        caminho,
        "pull",
        "--ff-only",
        "origin",
        branch,
    )


def excluir_branch(caminho, nome):
    nome = nome.strip()

    if not nome:
        raise ValueError("Selecione uma branch para excluir.")

    if nome == obter_branch_atual(caminho):
        raise ValueError("Não é possível excluir a branch atual.")

    return executar_git(caminho, "branch", "--delete", nome)


def clonar_repositorio(url, destino):
    url = url.strip()
    destino = Path(destino)

    if not url:
        raise ValueError("Informe a URL do repositório.")

    if destino.exists() and any(destino.iterdir()):
        raise ValueError("A pasta de destino precisa estar vazia.")

    destino.parent.mkdir(parents=True, exist_ok=True)
    return executar_git_externo("clone", url, str(destino))


CONTEUDO_GITIGNORE = """# Python
__pycache__/
*.py[cod]
*.pyd
.venv/
venv/

# IDEs
.idea/
.vscode/

# Empacotamento
build/
dist/
*.spec

# Sistema operacional
.DS_Store
Thumbs.db

# Configurações locais e segredos
.env
*.local
"""


def criar_gitignore(caminho):
    arquivo = Path(caminho) / ".gitignore"
    existentes = set()

    if arquivo.exists():
        existentes = set(
            arquivo.read_text(encoding="utf-8").splitlines()
        )

    novas_linhas = [
        linha
        for linha in CONTEUDO_GITIGNORE.splitlines()
        if linha and linha not in existentes
    ]

    if not novas_linhas:
        return "O .gitignore já está atualizado."

    prefixo = "\n" if arquivo.exists() and arquivo.stat().st_size else ""

    with arquivo.open("a", encoding="utf-8", newline="\n") as saida:
        saida.write(prefixo + "\n".join(novas_linhas) + "\n")

    return "O .gitignore foi criado ou atualizado."
