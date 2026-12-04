# Agenda da Coordenação — demonstração no Codespace

O sistema já está rodando na porta **8000** (o navegador abre sozinho; se não abrir, veja a aba **PORTAS**
aqui embaixo e clique no ícone de globo da linha 8000).

Esta versão usa um banco SQLite com dados de exemplo. A instalação de verdade (servidor Ubuntu com
SQL Server) está no `README.md`, seção Instalação.

## Logins de demonstração

| Perfil | Login | Senha |
|---|---|---|
| Coordenação | `coordenacao@demo.edu` | `Coord2026!` |
| Aluno | RA `1234567` ou `7654321` | `Aluno2026!` |
| Administração | tela `/#admin` (atalho no topo) | chave `dev` |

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
pkill -f uvicorn; rm -f dev.db; bash .devcontainer/iniciar.sh   # voltar os dados ao início
```
