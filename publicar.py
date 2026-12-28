"""Envia o painel para a página do projeto no GitHub, para abrir no celular.

Só envia a página pronta. Não envia preços baixados, senhas nem dados pessoais.
"""

import shutil
import subprocess
import time
from pathlib import Path

PASTA = Path(__file__).parent
PAGINA = PASTA / ".pagina"          # cópia separada, só com o que vai para a internet
INTERVALO = 10 * 60                 # o GitHub aceita cerca de 10 publicações por hora
_ultimo_envio = 0.0


def _git(*comando, pasta=PAGINA):
    return subprocess.run(["git", *comando], cwd=pasta, check=True, capture_output=True, text=True, timeout=90).stdout.strip()


def ligado():
    return (PASTA / ".git").exists()


def enviar(painel, agora=False):
    """Publica o painel. Se a internet falhar, avisa e segue: o próximo envio resolve."""
    global _ultimo_envio
    if not ligado() or (not agora and time.time() - _ultimo_envio < INTERVALO):
        return False
    try:
        if not (PAGINA / ".git").exists():
            PAGINA.mkdir(exist_ok=True)
            _git("init", "-b", "gh-pages")
            _git("remote", "add", "origin", _git("remote", "get-url", "origin", pasta=PASTA))
            for campo in ("user.name", "user.email"):
                _git("config", campo, _git("config", campo, pasta=PASTA))
            (PAGINA / ".nojekyll").write_text("")
        shutil.copyfile(painel, PAGINA / "index.html")
        _git("add", "-A")
        existe = subprocess.run(["git", "rev-parse", "HEAD"], cwd=PAGINA, capture_output=True).returncode == 0
        # Mantém uma versão só, para o projeto não crescer a cada atualização.
        _git("commit", *(["--amend"] if existe else []), "--allow-empty", "-m", "Painel do campeonato")
        _git("push", "--force", "origin", "gh-pages")
        _ultimo_envio = time.time()
        print("Página do celular atualizada.", flush=True)
        return True
    except (subprocess.SubprocessError, OSError) as erro:
        print(f"Não consegui atualizar a página do celular ({type(erro).__name__}). Tento de novo no próximo ciclo.", flush=True)
        return False
