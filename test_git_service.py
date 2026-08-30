import tempfile
import unittest
from pathlib import Path

from git_service import (
    clonar_repositorio,
    configurar_remoto,
    criar_branch,
    criar_commit,
    criar_gitignore,
    enviar_para_remoto,
    excluir_branch,
    executar_git,
    executar_git_externo,
    listar_branches,
    obter_status_sincronizacao,
)


class GitServiceTest(unittest.TestCase):
    def setUp(self):
        self.temporario = tempfile.TemporaryDirectory()
        self.raiz = Path(self.temporario.name)
        self.repositorio = self.raiz / "projeto"
        self.repositorio.mkdir()

        executar_git_externo("init", str(self.repositorio))
        executar_git(self.repositorio, "config", "user.name", "Teste")
        executar_git(
            self.repositorio,
            "config",
            "user.email",
            "teste@example.com",
        )

        (self.repositorio / "arquivo.txt").write_text(
            "conteúdo inicial",
            encoding="utf-8",
        )
        criar_commit(self.repositorio, "Commit inicial")

    def tearDown(self):
        self.temporario.cleanup()

    def test_branch_e_exclusao(self):
        criar_branch(self.repositorio, "teste")
        executar_git(self.repositorio, "switch", "master")
        excluir_branch(self.repositorio, "teste")
        self.assertNotIn("teste", listar_branches(self.repositorio))

    def test_gitignore(self):
        resultado = criar_gitignore(self.repositorio)
        conteudo = (self.repositorio / ".gitignore").read_text(
            encoding="utf-8"
        )
        self.assertIn("criado ou atualizado", resultado)
        self.assertIn("__pycache__/", conteudo)
        self.assertIn("dist/", conteudo)

    def test_push_status_e_clone_local(self):
        remoto = self.raiz / "remoto.git"
        clone = self.raiz / "clone"
        executar_git_externo("init", "--bare", str(remoto))
        configurar_remoto(self.repositorio, str(remoto))
        enviar_para_remoto(self.repositorio)

        status = obter_status_sincronizacao(self.repositorio)
        self.assertEqual(0, status["adiante"])
        self.assertEqual(0, status["atras"])

        clonar_repositorio(str(remoto), clone)
        self.assertTrue((clone / ".git").is_dir())
        self.assertTrue((clone / "arquivo.txt").is_file())


if __name__ == "__main__":
    unittest.main()
