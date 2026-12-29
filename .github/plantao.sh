#!/usr/bin/env bash
# Fica ligado durante o pregão: atualiza o placar, publica a página e espera a próxima visita.
# Uso: plantao.sh nuvem | nuvem-agora
set -uo pipefail
comando=$1
limite=$((SECONDS + 320 * 60))      # o GitHub encerra qualquer tarefa com 6 horas
falhas=0

# O && em cada linha é necessário: dentro de um if, o Bash ignora o "set -e".
publicar() (
  rm -rf pagina && mkdir pagina &&
  cp resultados/campeonato.html pagina/index.html &&
  touch pagina/.nojekyll &&
  cd pagina &&
  git init -q -b gh-pages &&
  git config user.name "github-actions[bot]" &&
  git config user.email "$EMAIL" &&
  git add -A &&
  git commit -q -m "Painel do campeonato" &&
  git push -q --force "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" gh-pages
)

guardar() (
  git config user.name "github-actions[bot]" &&
  git config user.email "$EMAIL" &&
  git add campeonato*.json || exit 1
  git diff --cached --quiet || git commit -q -m "Registro do campeonato" || exit 1
  # Compara com o servidor para reenviar um registro que não tenha subido antes.
  if [ -n "$(git log --oneline @{upstream}..HEAD)" ]; then git pull -q --rebase && git push -q; fi
)

while :; do
  recado=$(mktemp)
  if GITHUB_OUTPUT=$recado python3 rodar.py "$comando"; then
    espera=$(sed -n 's/^espera=//p' "$recado")
    if grep -q '^mudou=sim' "$recado"; then
      if guardar && publicar; then falhas=0; else falhas=$((falhas + 1)); espera=60; fi
    else
      falhas=0
    fi
    comando=nuvem
  else
    falhas=$((falhas + 1)); espera=60
  fi
  if ((falhas >= 10)); then echo "Dez falhas seguidas: desisto."; exit 1; fi
  if ((espera == 0)); then echo "Trabalho do dia encerrado."; exit 0; fi
  if ((SECONDS + espera > limite)); then
    echo "Passo o plantão para uma tarefa nova."
    gh workflow run campeonato.yml -R "$GITHUB_REPOSITORY" -f continuar=true
    exit $?
  fi
  sleep "$espera"
done
