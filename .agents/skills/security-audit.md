# Skill: Auditoria Pré-Commit
Antes de finalizar qualquer tarefa:
1. Rode `git diff --cached --stat` e garanta que o total de linhas modificadas não ultrapassa 200 linhas.
2. Verifique se há secrets, tokens ou IPs privados expostos no código.
3. Valide se `.env` está ignorado no Git.
