---
name: aprender
description: Extrai lições técnicas e salva em .agents/memory/ com deduplicação, limite de 35 linhas por ficha, particionamento por domínio e arquivamento automático.
---

# Skill: Memória Compacta Anti-Transbordamento

Ao registrar um novo aprendizado, execute obrigatoriamente nesta ordem:

1. **Deduplicação:** Leia `.agents/memory/INDEX.md`. Se já houver uma ficha sobre o mesmo tema/tag, edite e consolide a ficha existente mantendo o limite de **35 linhas**, em vez de criar um arquivo novo.
2. **Formato Rígido (Máx. 35 linhas):** Crie ou atualize `.agents/memory/notes/MXXX-slug-curto.md` contendo apenas: Título, `Tags`, `Problema` (1 frase), `Solução` (comando/trecho mínimo) e `Armadilha` (o que evitar).
3. **Controle de Teto e Sharding:** Se a tabela do `INDEX.md` atingir **50 linhas**, particione por domínio (`INDEX-backend.md`, `INDEX-frontend.md`, `INDEX-sec-infra.md`, `INDEX-hardware.md`), deixando no `INDEX.md` raiz apenas os links. Se uma lição virar padrão universal, promova para `.agents/rules/` e mova a ficha para `.agents/memory/archive/`.
