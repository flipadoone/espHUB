---
name: dividir-commit
description: Verifica o total de linhas em stage antes do commit e divide obrigatoriamente em dois ou mais commits atômicos caso ultrapasse o teto rígido de 200 linhas.
---

# Skill: Divisão Obrigatória de Commits (> 200 linhas)

O hook `.git/hooks/pre-commit` bloqueia qualquer commit com mais de **200 linhas** (`adições + remoções`). Se um commit planejado ou em stage ultrapassar esse teto, **divida em dois (ou mais) commits**:

1. **Medir antes de commitar:**
   ```bash
   git diff --cached --numstat | awk '{ add += $1; del += $2 } END { print add + del + 0 }'
   ```
2. **Se `> 200` (ou risco de passar de `150` linhas na revisão):**
   - **Caso A — Múltiplos arquivos:** Retire parte dos arquivos do stage (`git reset HEAD <arquivo>`) e faça 2 commits separados (ex: Parte 1 estrutura/config, Parte 2 lógica/rotas).
   - **Caso B — Arquivo único > 200 linhas:** Divida o arquivo em dois módulos coesos (ex: `modes_rf.js` e `modes_lab.js`) ou faça em 2 commits incrementais (`git add -p` / esqueleto + implementação), mantendo cada commit válido e testável.
3. **Nomenclatura:** Use sufixo claro na mensagem semântica quando pertencer à mesma etapa (ex: `feat: implementar hub WebSocket (parte 1/2)` e `feat: implementar broadcast do hub WebSocket (parte 2/2)`).
