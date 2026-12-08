# M001 — Governança Git e Revisão Humana
- **Contexto:** Evitar PRs/commits gigantes gerados por IA e vazamento de credenciais.
- **Solução:** Hook `pre-commit` contando linhas via `git diff --cached --numstat` (teto: 200 linhas) + `.geminiignore`/`.cursorignore` bloqueando leitura do `.env`.
- **Armadilha evitada:** `.gitignore` sozinho não impede agentes de IA de lerem `.env` localmente.
