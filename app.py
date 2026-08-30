import os
import ctypes
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path


def _preparar_tcl_no_windows():
    """Inicializa o Tcl antes do Tkinter em instalações Windows afetadas."""
    if os.name != "nt":
        return

    candidatos = [
        Path(getattr(sys, "_MEIPASS", "")) / "tcl86t.dll",
        Path(sys.base_prefix) / "DLLs" / "tcl86t.dll",
        Path(sys.executable).parent / "tcl86t.dll",
    ]

    for dll in candidatos:
        if not dll.is_file():
            continue
        try:
            biblioteca = ctypes.WinDLL(str(dll))
            biblioteca.Tcl_FindExecutable.argtypes = [ctypes.c_char_p]
            biblioteca.Tcl_FindExecutable(sys.executable.encode("utf-8"))
            return
        except (OSError, AttributeError):
            continue


_preparar_tcl_no_windows()

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from banco import (
    cadastrar_repositorio,
    excluir_repositorio,
    garantir_tabela,
    listar_repositorios,
)

from git_service import (
    baixar_do_remoto,
    clonar_repositorio,
    configurar_remoto,
    criar_branch,
    criar_commit,
    criar_gitignore,
    enviar_para_remoto,
    excluir_branch,
    iniciar_repositorio,
    listar_branches,
    mesclar_branch,
    obter_arquivos_modificados,
    obter_branch_atual,
    obter_historico,
    obter_remoto,
    obter_status_sincronizacao,
    trocar_branch,
    verificar_repositorio,
)


repositorios = []


def _porta_aberta(porta=8000):
    try:
        with socket.create_connection(("127.0.0.1", porta), timeout=0.4):
            return True
    except OSError:
        return False


def iniciar_banco_local():
    """Inicia o DynamoDB Local sem abrir uma janela de terminal."""
    if _porta_aberta():
        garantir_tabela()
        return

    pasta = Path(os.environ.get("DYNAMODB_LOCAL_HOME", r"C:\DynamoDBLocal"))
    arquivo_jar = pasta / "DynamoDBLocal.jar"
    pasta_bibliotecas = pasta / "DynamoDBLocal_lib"
    java = shutil.which("java")

    if not java:
        raise RuntimeError("Java não foi encontrado no computador.")
    if not arquivo_jar.is_file() or not pasta_bibliotecas.is_dir():
        raise RuntimeError(
            "O DynamoDB Local não foi encontrado em C:\\DynamoDBLocal."
        )

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen(
        [
            java,
            f"-Djava.library.path={pasta_bibliotecas}",
            "-jar",
            str(arquivo_jar),
            "-sharedDb",
        ],
        cwd=str(pasta),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
    )

    limite = time.monotonic() + 15
    while time.monotonic() < limite:
        if _porta_aberta():
            garantir_tabela()
            return
        time.sleep(0.25)

    raise RuntimeError("O DynamoDB Local não respondeu na porta 8000.")


def executar_em_segundo_plano(descricao, operacao, ao_concluir=None):
    status_execucao.config(text=descricao)
    janela.config(cursor="watch")

    def finalizar(resultado=None, erro=None):
        janela.config(cursor="")

        if erro:
            status_execucao.config(text="A operação falhou")
            messagebox.showerror(
                "Operação não concluída",
                str(erro),
            )
            return

        status_execucao.config(text="Operação concluída")

        if ao_concluir:
            ao_concluir(resultado)

    def executar():
        try:
            resultado = operacao()
            janela.after(0, finalizar, resultado, None)
        except Exception as erro:
            janela.after(0, finalizar, None, erro)

    threading.Thread(
        target=executar,
        daemon=True,
    ).start()


def atualizar_lista():
    global repositorios

    try:
        repositorios = listar_repositorios()
        lista_repositorios.delete(0, tk.END)

        for repositorio in repositorios:
            lista_repositorios.insert(
                tk.END,
                repositorio["nome"],
            )

        limpar_detalhes()

    except Exception as erro:
        messagebox.showerror(
            "Erro no banco",
            "Não foi possível consultar o DynamoDB Local."
            f"\n\n{erro}",
        )


def adicionar_repositorio():
    caminho = filedialog.askdirectory(
        title="Selecione a pasta do projeto"
    )

    if not caminho:
        return

    if not verificar_repositorio(caminho):
        resposta = messagebox.askyesno(
            "Inicializar repositório",
            "Essa pasta ainda não possui um repositório Git."
            "\n\nDeseja executar o Git init nela?",
        )

        if not resposta:
            return

        try:
            iniciar_repositorio(caminho)

        except RuntimeError as erro:
            messagebox.showerror(
                "Erro do Git",
                str(erro),
            )
            return

    nome = Path(caminho).name

    try:
        cadastrar_repositorio(nome, caminho)
        atualizar_lista()

        messagebox.showinfo(
            "Repositório cadastrado",
            f"{nome} foi adicionado com sucesso.",
        )

    except Exception as erro:
        messagebox.showerror(
            "Erro",
            str(erro),
        )


def repositorio_selecionado():
    selecao = lista_repositorios.curselection()

    if not selecao:
        return None

    indice = selecao[0]

    if indice >= len(repositorios):
        return None

    return repositorios[indice]


def mostrar_detalhes(event=None):
    repositorio = repositorio_selecionado()

    if not repositorio:
        return

    caminho = repositorio["caminho"]

    try:
        nome_valor.config(
            text=repositorio["nome"]
        )

        caminho_valor.config(
            text=caminho
        )

        branch_atual = obter_branch_atual(caminho)

        branch_valor.config(
            text=branch_atual or "-"
        )

        remoto = obter_remoto(caminho)

        remoto_valor.config(
            text=(
                remoto
                or "Nenhum repositório remoto configurado"
            )
        )

        sincronizacao = obter_status_sincronizacao(caminho)
        sincronizacao_valor.config(
            text=sincronizacao["mensagem"]
        )

        branches = listar_branches(caminho)
        caixa_branches["values"] = branches

        if branch_atual in branches:
            caixa_branches.set(branch_atual)

        elif branches:
            caixa_branches.current(0)

        else:
            caixa_branches.set("")

        lista_arquivos.delete(0, tk.END)
        arquivos = obter_arquivos_modificados(caminho)

        if arquivos:
            for arquivo in arquivos:
                lista_arquivos.insert(
                    tk.END,
                    arquivo,
                )

        else:
            lista_arquivos.insert(
                tk.END,
                "Nenhuma alteração encontrada.",
            )

        lista_historico.delete(0, tk.END)
        historico = obter_historico(caminho)

        if historico:
            for commit in historico:
                lista_historico.insert(
                    tk.END,
                    commit,
                )

        else:
            lista_historico.insert(
                tk.END,
                "Nenhum commit encontrado.",
            )

    except RuntimeError as erro:
        messagebox.showerror(
            "Erro do Git",
            str(erro),
        )


def atualizar_repositorio():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    mostrar_detalhes()


def abrir_pasta():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    caminho = repositorio["caminho"]

    if not Path(caminho).exists():
        messagebox.showerror(
            "Pasta não encontrada",
            "A pasta deste repositório não existe mais.",
        )
        return

    try:
        os.startfile(caminho)

    except OSError as erro:
        messagebox.showerror(
            "Não foi possível abrir a pasta",
            str(erro),
        )


def criar_nova_branch():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    nome = simpledialog.askstring(
        "Criar branch",
        "Digite o nome da nova branch:",
        parent=janela,
    )

    if nome is None:
        return

    nome = nome.strip()

    if not nome:
        messagebox.showwarning(
            "Nome necessário",
            "Digite o nome da nova branch.",
        )
        return

    try:
        criar_branch(
            repositorio["caminho"],
            nome,
        )

        mostrar_detalhes()

        messagebox.showinfo(
            "Branch criada",
            f"A branch {nome} foi criada e selecionada.",
        )

    except (RuntimeError, ValueError) as erro:
        messagebox.showerror(
            "Não foi possível criar a branch",
            str(erro),
        )


def mudar_de_branch():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    nome = caixa_branches.get().strip()

    if not nome:
        messagebox.showwarning(
            "Branch necessária",
            "Selecione uma branch na lista.",
        )
        return

    caminho = repositorio["caminho"]
    branch_atual = obter_branch_atual(caminho)

    if nome == branch_atual:
        messagebox.showinfo(
            "Branch atual",
            f"Você já está na branch {nome}.",
        )
        return

    try:
        trocar_branch(caminho, nome)
        mostrar_detalhes()

        messagebox.showinfo(
            "Branch alterada",
            f"Agora você está na branch {nome}.",
        )

    except RuntimeError as erro:
        messagebox.showerror(
            "Não foi possível trocar de branch",
            str(erro),
        )


def mesclar_branch_selecionada():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    caminho = repositorio["caminho"]
    branch_origem = caixa_branches.get().strip()
    branch_atual = obter_branch_atual(caminho)

    if not branch_origem:
        messagebox.showwarning(
            "Branch necessária",
            "Selecione a branch que será mesclada.",
        )
        return

    if branch_origem == branch_atual:
        messagebox.showwarning(
            "Mesclagem inválida",
            "Selecione uma branch diferente da branch atual.",
        )
        return

    arquivos = obter_arquivos_modificados(caminho)

    if arquivos:
        messagebox.showwarning(
            "Alterações pendentes",
            "Crie um commit antes de mesclar branches.",
        )
        return

    confirmar = messagebox.askyesno(
        "Mesclar branch",
        f"Branch atual: {branch_atual}\n"
        f"Branch que será mesclada: {branch_origem}\n\n"
        f"As alterações de {branch_origem} serão trazidas "
        f"para {branch_atual}.\n\n"
        "Deseja continuar?",
    )

    if not confirmar:
        return

    try:
        resultado = mesclar_branch(
            caminho,
            branch_origem,
        )

        mostrar_detalhes()

        messagebox.showinfo(
            "Mesclagem concluída",
            resultado or "As branches foram mescladas.",
        )

    except (RuntimeError, ValueError) as erro:
        messagebox.showerror(
            "Não foi possível mesclar",
            str(erro),
        )


def configurar_repositorio_remoto():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    caminho = repositorio["caminho"]

    try:
        remoto_atual = obter_remoto(caminho)

    except RuntimeError:
        remoto_atual = ""

    url = simpledialog.askstring(
        "Configurar GitHub",
        "Cole a URL do repositório no GitHub:",
        initialvalue=remoto_atual or "",
        parent=janela,
    )

    if url is None:
        return

    url = url.strip()

    if not url:
        messagebox.showwarning(
            "URL necessária",
            "Informe a URL do repositório remoto.",
        )
        return

    try:
        configurar_remoto(caminho, url)
        remoto_valor.config(text=url)

        messagebox.showinfo(
            "GitHub configurado",
            "O repositório remoto foi configurado.",
        )

    except (RuntimeError, ValueError) as erro:
        messagebox.showerror(
            "Não foi possível configurar o GitHub",
            str(erro),
        )


def fazer_commit():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    mensagem = campo_mensagem.get().strip()

    if not mensagem:
        messagebox.showwarning(
            "Mensagem necessária",
            "Digite uma mensagem para o commit.",
        )
        return

    confirmar = messagebox.askyesno(
        "Criar commit",
        "Todos os arquivos modificados serão incluídos."
        f"\n\nMensagem: {mensagem}"
        "\n\nDeseja continuar?",
    )

    if not confirmar:
        return

    try:
        criar_commit(
            repositorio["caminho"],
            mensagem,
        )

        campo_mensagem.delete(0, tk.END)
        mostrar_detalhes()

        messagebox.showinfo(
            "Commit criado",
            "O commit foi criado com sucesso.",
        )

    except (RuntimeError, ValueError) as erro:
        messagebox.showerror(
            "Não foi possível criar o commit",
            str(erro),
        )


def enviar_ao_github():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    caminho = repositorio["caminho"]
    remoto = obter_remoto(caminho)
    branch = obter_branch_atual(caminho)

    if not remoto:
        messagebox.showwarning(
            "GitHub não configurado",
            "Configure o repositório remoto antes de enviar.",
        )
        return

    confirmar = messagebox.askyesno(
        "Enviar ao GitHub",
        f"Branch: {branch}\n"
        f"Destino: {remoto}\n\n"
        "Deseja enviar os commits ao GitHub?",
    )

    if not confirmar:
        return

    def concluido(resultado):
        mostrar_detalhes()
        messagebox.showinfo(
            "Envio concluído",
            resultado or "Os commits foram enviados ao GitHub.",
        )

    executar_em_segundo_plano(
        "Enviando commits ao GitHub...",
        lambda: enviar_para_remoto(caminho),
        concluido,
    )


def baixar_do_github():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    caminho = repositorio["caminho"]

    if not messagebox.askyesno(
        "Baixar do GitHub",
        "Deseja baixar as alterações da branch remota?",
    ):
        return

    def concluido(resultado):
        mostrar_detalhes()
        messagebox.showinfo(
            "Download concluído",
            resultado or "O projeto já estava atualizado.",
        )

    executar_em_segundo_plano(
        "Baixando alterações do GitHub...",
        lambda: baixar_do_remoto(caminho),
        concluido,
    )


def consultar_sincronizacao():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    caminho = repositorio["caminho"]

    def concluido(resultado):
        sincronizacao_valor.config(text=resultado["mensagem"])
        messagebox.showinfo(
            "Situação da sincronização",
            resultado["mensagem"],
        )

    executar_em_segundo_plano(
        "Consultando o GitHub...",
        lambda: obter_status_sincronizacao(caminho, atualizar=True),
        concluido,
    )


def excluir_branch_selecionada():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    nome = caixa_branches.get().strip()

    if not messagebox.askyesno(
        "Excluir branch",
        f"Deseja excluir a branch local {nome}?",
    ):
        return

    try:
        excluir_branch(repositorio["caminho"], nome)
        mostrar_detalhes()
        messagebox.showinfo(
            "Branch excluída",
            f"A branch {nome} foi excluída.",
        )
    except (RuntimeError, ValueError) as erro:
        messagebox.showerror("Não foi possível excluir", str(erro))


def preparar_gitignore():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    try:
        resultado = criar_gitignore(repositorio["caminho"])
        mostrar_detalhes()
        messagebox.showinfo(".gitignore", resultado)
    except OSError as erro:
        messagebox.showerror("Não foi possível criar o .gitignore", str(erro))


def clonar_do_github():
    url = simpledialog.askstring(
        "Clonar repositório",
        "Cole a URL HTTPS do repositório:",
        parent=janela,
    )

    if not url:
        return

    pasta_pai = filedialog.askdirectory(
        title="Selecione onde o projeto será salvo"
    )

    if not pasta_pai:
        return

    nome = Path(url.rstrip("/")).name

    if nome.lower().endswith(".git"):
        nome = nome[:-4]

    destino = Path(pasta_pai) / nome

    def concluido(resultado):
        try:
            cadastrar_repositorio(nome, str(destino))
            atualizar_lista()
            messagebox.showinfo(
                "Repositório clonado",
                resultado or f"Projeto salvo em:\n{destino}",
            )
        except Exception as erro:
            messagebox.showerror("Erro ao cadastrar", str(erro))

    executar_em_segundo_plano(
        "Clonando o repositório...",
        lambda: clonar_repositorio(url, destino),
        concluido,
    )


def remover_repositorio():
    repositorio = repositorio_selecionado()

    if not repositorio:
        messagebox.showwarning(
            "Seleção necessária",
            "Selecione um repositório.",
        )
        return

    resposta = messagebox.askyesno(
        "Remover cadastro",
        f"Remover {repositorio['nome']} da lista?"
        "\n\nA pasta e os arquivos não serão excluídos.",
    )

    if not resposta:
        return

    try:
        excluir_repositorio(
            repositorio["chave"]
        )

        atualizar_lista()

    except Exception as erro:
        messagebox.showerror(
            "Erro no banco",
            str(erro),
        )


def limpar_detalhes():
    nome_valor.config(
        text="Nenhum repositório selecionado"
    )

    caminho_valor.config(text="-")
    branch_valor.config(text="-")

    remoto_valor.config(
        text="Nenhum repositório remoto configurado"
    )
    sincronizacao_valor.config(text="-")

    caixa_branches.set("")
    caixa_branches["values"] = []

    lista_arquivos.delete(0, tk.END)
    lista_historico.delete(0, tk.END)
    campo_mensagem.delete(0, tk.END)


# Janela principal

janela = tk.Tk()
janela.title("Git Desktop Local")
janela.geometry("1000x700")
janela.minsize(850, 600)

estilo = ttk.Style()
estilo.theme_use("clam")
estilo.configure(
    "TButton",
    font=("Segoe UI", 10),
    padding=(10, 6),
)
estilo.configure(
    "Accent.TButton",
    foreground="white",
    background="#0969da",
)
estilo.map(
    "Accent.TButton",
    background=[("active", "#0757b8")],
)
estilo.configure(
    "Danger.TButton",
    foreground="white",
    background="#cf222e",
)
estilo.map(
    "Danger.TButton",
    background=[("active", "#a40e26")],
)


# Painel esquerdo

painel_esquerdo = ttk.Frame(
    janela,
    padding=15,
)

painel_esquerdo.pack(
    side=tk.LEFT,
    fill=tk.Y,
)

ttk.Label(
    painel_esquerdo,
    text="Repositórios",
    font=("Segoe UI", 16, "bold"),
).pack(
    anchor=tk.W,
    pady=(0, 10),
)

lista_repositorios = tk.Listbox(
    painel_esquerdo,
    width=30,
    font=("Segoe UI", 11),
    exportselection=False,
)

lista_repositorios.pack(
    fill=tk.BOTH,
    expand=True,
)

lista_repositorios.bind(
    "<<ListboxSelect>>",
    mostrar_detalhes,
)

ttk.Button(
    painel_esquerdo,
    text="Adicionar repositório",
    command=adicionar_repositorio,
).pack(
    fill=tk.X,
    pady=(10, 5),
)

ttk.Button(
    painel_esquerdo,
    text="Clonar do GitHub",
    command=clonar_do_github,
    style="Accent.TButton",
).pack(
    fill=tk.X,
    pady=(0, 5),
)

ttk.Button(
    painel_esquerdo,
    text="Remover da lista",
    command=remover_repositorio,
).pack(fill=tk.X)


# Painel direito

painel_direito = ttk.Frame(
    janela,
    padding=20,
)

painel_direito.pack(
    side=tk.RIGHT,
    fill=tk.BOTH,
    expand=True,
)

nome_valor = ttk.Label(
    painel_direito,
    text="Nenhum repositório selecionado",
    font=("Segoe UI", 20, "bold"),
)

nome_valor.pack(anchor=tk.W)

caminho_valor = ttk.Label(
    painel_direito,
    text="-",
    foreground="#555555",
)

caminho_valor.pack(
    anchor=tk.W,
    pady=(5, 15),
)

ttk.Label(
    painel_direito,
    text="Repositório remoto:",
).pack(anchor=tk.W)

remoto_valor = ttk.Label(
    painel_direito,
    text="Nenhum repositório remoto configurado",
    foreground="#555555",
)

remoto_valor.pack(
    anchor=tk.W,
    pady=(3, 5),
)

ttk.Label(
    painel_direito,
    text="Sincronização:",
).pack(anchor=tk.W)

sincronizacao_valor = ttk.Label(
    painel_direito,
    text="-",
    foreground="#0969da",
    font=("Segoe UI", 10, "bold"),
)
sincronizacao_valor.pack(
    anchor=tk.W,
    pady=(3, 8),
)

ttk.Button(
    painel_direito,
    text="Configurar GitHub",
    command=configurar_repositorio_remoto,
).pack(
    anchor=tk.W,
    pady=(0, 15),
)

ttk.Label(
    painel_direito,
    text="Branch atual:",
).pack(anchor=tk.W)

branch_valor = ttk.Label(
    painel_direito,
    text="-",
    font=("Segoe UI", 11, "bold"),
)

branch_valor.pack(
    anchor=tk.W,
    pady=(0, 10),
)

ttk.Label(
    painel_direito,
    text="Branches disponíveis:",
).pack(anchor=tk.W)

caixa_branches = ttk.Combobox(
    painel_direito,
    state="readonly",
    font=("Segoe UI", 10),
)

caixa_branches.pack(
    fill=tk.X,
    pady=(5, 10),
)


# Botões de ações

painel_botoes = ttk.Frame(painel_direito)

painel_botoes.pack(
    fill=tk.X,
    pady=(0, 15),
)

ttk.Button(
    painel_botoes,
    text="Atualizar",
    command=atualizar_repositorio,
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes,
    text="Abrir pasta",
    command=abrir_pasta,
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes,
    text="Criar branch",
    command=criar_nova_branch,
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes,
    text="Trocar branch",
    command=mudar_de_branch,
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes,
    text="Mesclar branch",
    command=mesclar_branch_selecionada,
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes,
    text="Enviar ao GitHub",
    command=enviar_ao_github,
    style="Accent.TButton",
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes,
    text="Baixar do GitHub",
    command=baixar_do_github,
    style="Accent.TButton",
).pack(side=tk.LEFT)

painel_botoes_2 = ttk.Frame(painel_direito)
painel_botoes_2.pack(
    fill=tk.X,
    pady=(0, 15),
)

ttk.Button(
    painel_botoes_2,
    text="Verificar sincronização",
    command=consultar_sincronizacao,
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes_2,
    text="Criar/atualizar .gitignore",
    command=preparar_gitignore,
).pack(
    side=tk.LEFT,
    padx=(0, 5),
)

ttk.Button(
    painel_botoes_2,
    text="Excluir branch",
    command=excluir_branch_selecionada,
    style="Danger.TButton",
).pack(side=tk.LEFT)


# Alterações e commit

painel_alteracoes = ttk.Frame(painel_direito)
painel_alteracoes.pack(
    fill=tk.BOTH,
    expand=True,
    pady=(5, 15),
)

painel_arquivos = ttk.Frame(painel_alteracoes)
painel_arquivos.pack(
    side=tk.LEFT,
    fill=tk.BOTH,
    expand=True,
)

ttk.Label(
    painel_arquivos,
    text="Arquivos modificados",
    font=("Segoe UI", 12, "bold"),
).pack(anchor=tk.W)

lista_arquivos = tk.Listbox(
    painel_arquivos,
    height=8,
    font=("Consolas", 10),
)
lista_arquivos.pack(
    fill=tk.BOTH,
    expand=True,
    pady=(5, 0),
)

painel_commit = ttk.LabelFrame(
    painel_alteracoes,
    text="Criar commit",
    padding=12,
)
painel_commit.pack(
    side=tk.RIGHT,
    fill=tk.Y,
    padx=(15, 0),
)

ttk.Label(
    painel_commit,
    text="Mensagem do commit:",
    font=("Segoe UI", 10, "bold"),
).pack(anchor=tk.W)

campo_mensagem = ttk.Entry(
    painel_commit,
    width=34,
    font=("Segoe UI", 11),
)
campo_mensagem.pack(
    fill=tk.X,
    pady=(8, 12),
)

ttk.Button(
    painel_commit,
    text="Criar commit",
    command=fazer_commit,
).pack(fill=tk.X)


# Histórico

ttk.Label(
    painel_direito,
    text="Histórico de commits",
    font=("Segoe UI", 12, "bold"),
).pack(anchor=tk.W)

lista_historico = tk.Listbox(
    painel_direito,
    height=8,
    font=("Consolas", 10),
)

lista_historico.pack(
    fill=tk.BOTH,
    expand=True,
    pady=(5, 0),
)

status_execucao = ttk.Label(
    janela,
    text="Pronto",
    anchor=tk.W,
    padding=(10, 5),
    foreground="#555555",
)
status_execucao.pack(
    side=tk.BOTTOM,
    fill=tk.X,
)


try:
    iniciar_banco_local()
except Exception as erro:
    messagebox.showerror(
        "Banco local não iniciado",
        "Não foi possível iniciar automaticamente o DynamoDB Local."
        f"\n\n{erro}",
    )

atualizar_lista()
janela.mainloop()
