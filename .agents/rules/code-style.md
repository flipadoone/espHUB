# Padrões de Arquitetura, Estilo e Revisão Humana
1. **Spec-Driven Development:** Siga estritamente a especificação em `docs/specs/` antes de criar arquivos novos.
2. **Commits Revisáveis (Máx. 200 linhas):** Todo commit deve ter no máximo **200 linhas alteradas** (adições + remoções) para ser viável de um ser humano revisar com atenção.
3. **Quebra de Tarefas:** Se uma feature exigir mais de 200 linhas, divida a implementação em etapas menores (ex: 1. model/schema, 2. service/lógica, 3. rota/UI, 4. testes) e faça um commit semântico (`feat:`, `fix:`, `docs:`, `chore:`, `sec:`) para cada etapa.
