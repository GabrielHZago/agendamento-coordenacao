# Agenda da Coordenação — demonstração no Codespace

O sistema já está rodando na porta **8000** (o navegador abre sozinho; se não abrir, veja a aba **PORTAS**
aqui embaixo e clique no ícone de globo da linha 8000).

Esta versão usa um banco SQLite com dados de exemplo. A instalação de verdade (servidor Ubuntu com
SQL Server) está no `README.md`, seção Instalação.

## Logins de demonstração

| Perfil | Login | Senha |
|---|---|---|
| Coordenação | `coordenacao@demo.edu` | `Coord2026!` |
| Aluno | RA `1234567` (Lucas), `7654321` (Beatriz) ou `2223334` (Rafael) | `Aluno2026!` |
| Administração | tela `/#admin` (atalho no topo) | chave `dev` |

## Dados de exemplo

O banco já começa com: três reuniões confirmadas nos próximos dias (uma de cada aluno), dois atestados
esperando resposta da coordenação, um horário bloqueado na próxima quinta (15h às 16h) e, no histórico
do Lucas, uma reunião realizada com avaliação e outra cancelada.

As datas são calculadas a partir do dia em que o banco foi criado. Se o Codespace ficou parado por dias,
**recrie os dados antes de apresentar** (último comando abaixo), para as reuniões voltarem a ser futuras.

## Compartilhar com quem não tem conta no GitHub

1. Aba **PORTAS** → botão direito na porta 8000 → **Visibilidade da porta** → **Pública**
   (o script de início já tenta fazer isso sozinho).
2. Copie o **Endereço encaminhado** e mande o link. Abre no celular também.

O link só funciona enquanto o Codespace estiver ligado. Ele desliga após 30 minutos sem uso
(dá para aumentar até 4 horas em github.com/settings/codespaces). Para religar, abra o Codespace de novo:
o sistema sobe sozinho e o link continua o mesmo.

## Se algo der errado

```bash
tail -f /tmp/agendamento.log        # ver os erros do servidor
bash .devcontainer/iniciar.sh       # subir o servidor de novo
pkill -f uvicorn; rm -rf dev.db uploads; bash .devcontainer/iniciar.sh   # recriar os dados de exemplo
```
