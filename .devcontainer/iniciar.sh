#!/usr/bin/env bash
# Sobe o sistema no Codespace: banco SQLite com dados de demonstração + servidor na porta 8000.
# Roda a cada início do Codespace (inclusive depois de ele ser pausado por inatividade).
set -u
cd "$(dirname "$0")/.."

# Codespace criado antes dos exemplos não tem o httpx (requirements-dev): instala na hora
python -c "import httpx" 2>/dev/null || pip install -q --no-cache-dir -r requirements-dev.txt
python -m app.seed_exemplos        # banco novo: contas de demonstração + agendamentos de exemplo

if ! curl -fs http://127.0.0.1:8000/api/saude >/dev/null 2>&1; then
  # setsid + nohup: o servidor continua rodando depois que este script termina
  setsid nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > /tmp/agendamento.log 2>&1 < /dev/null &
fi

# Deixa o endereço público, para quem recebeu o link abrir sem conta no GitHub.
# Se não der (permissão do token), faça pela aba PORTAS: botão direito > Visibilidade da porta > Pública.
if [ -n "${CODESPACE_NAME:-}" ]; then
  gh codespace ports visibility 8000:public -c "$CODESPACE_NAME" >/dev/null 2>&1 \
    && echo "Porta 8000 pública: https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}" \
    || echo "Não consegui deixar a porta pública sozinho; faça pela aba PORTAS."
fi
