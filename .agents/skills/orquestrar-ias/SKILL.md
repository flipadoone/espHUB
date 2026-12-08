---
name: orquestrar-ias
description: Avalia a complexidade de cada etapa de uma Spec, escolhe a IA/modelo com melhor relação custo-benefício (menor gasto de tokens) e gera um quadro de handoff com tasks de até 200 linhas.
---

# Skill: Avaliação de Tarefas e Orquestração Econômica Multi-IA

1. **Triagem de Complexidade:**
   - **Nível 1 (Mecânica/Local):** CRUD simples, CSS, testes diretos -> Use modelo rápido/leve (Gemini Flash / Haiku) passando apenas o arquivo alvo.
   - **Nível 2 (Lógica/Integração):** Regras de negócio, endpoints, APIs -> Use modelo intermediário (Claude Sonnet / Gemini Pro) com a Spec e contratos.
   - **Nível 3 (Arquitetura/Sec):** Banco, auth/JWT, auditoria OWASP -> Use modelo de raciocínio profundo.
2. **Fatiamento (Máx. 200 linhas):** Quebre a Spec em tasks isoladas com 1 commit semântico cada e gere `docs/HANDOFF.md` com os prompts enxutos para cada etapa.
