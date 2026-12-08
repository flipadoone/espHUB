# Diretrizes de Segurança
1. **Zero Hardcoding:** Jamais insira chaves de API, senhas, tokens ou strings de conexão diretamente no código-fonte.
2. **Variáveis de Ambiente:** Toda credencial deve ser lida via variáveis de ambiente (`process.env`, `os.getenv`, etc.) e documentada no `.env.example`.
3. **Verificação de Git:** Antes de sugerir ou executar qualquer `git commit`, verifique se o arquivo `.env` está no `.gitignore`.
