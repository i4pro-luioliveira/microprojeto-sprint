# Gerenciador de Tarefas

Sistema CLI para gerenciamento de tarefas com funcionalidades de e-mail e interface colorida.

## Funcionalidades

- ✅ **Adicionar tarefas** com timestamp automático
- ✅ **Listar tarefas** com indicadores visuais (○ pendente, ✓ concluída)
- ✅ **Concluir tarefas** por ID
- ✅ **Remover tarefas** por ID
- ✅ **Persistência** automática em arquivo JSON
- ✅ **Saída colorida** (via colorama)
- ✅ **Envio de relatórios por e-mail** (via Brevo API)
- ✅ **Verificação de configuração** da API Brevo
- ✅ **Testes automatizados** abrangentes

## Instalação

1. **Clone/baixe os arquivos** para uma pasta local
2. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

## Uso

### Executar o aplicativo
```bash
python main.py
```

O menu interativo oferece as seguintes opções:
1. Adicionar tarefa
2. Listar tarefas  
3. Concluir tarefa
4. Remover tarefa
5. Sair
6. Enviar relatório por e-mail
7. Verificar configuração Brevo

### Configuração de E-mail (Brevo)

Para usar a funcionalidade de envio de e-mail:

1. **Crie uma conta gratuita** em [brevo.com](https://brevo.com)
2. **Gere uma API key** em Settings → API Keys
3. **Verifique seu e-mail de remetente** em Senders & IP → Senders
4. **Configure as variáveis de ambiente:**

**No Windows (PowerShell):**
```powershell
$env:BREVO_API_KEY = 'xkeysib-sua_chave_aqui'
$env:EMAIL_FROM = 'seu@email.com'
$env:EMAIL_TO = 'destinatario@email.com'  # opcional
```

**No Linux/Mac:**
```bash
export BREVO_API_KEY='xkeysib-sua_chave_aqui'
export EMAIL_FROM='seu@email.com'
export EMAIL_TO='destinatario@email.com'  # opcional
```

Se `EMAIL_TO` não estiver definido, o programa perguntará interativamente ao enviar.

### Verificar Configuração

Use a **opção 7** do menu para verificar:
- ✅ Se a API key é válida
- ✅ Qual conta está conectada
- ✅ Quais remetentes estão verificados
- ❌ Problemas de configuração com instruções de correção

## Estrutura dos Arquivos

```
├── main.py              # Aplicativo principal
├── test_main.py         # Testes automatizados
├── conftest.py          # Configurações do pytest
├── requirements.txt     # Dependências Python
├── README.md           # Este arquivo
└── tarefas.json        # Dados das tarefas (criado automaticamente)
```

## Testes

O projeto inclui **22 testes automatizados** que cobrem:

### Classes de Teste
- **TestGerenciadorTarefas** (10 testes)
  - Inicialização com/sem arquivo existente
  - Adicionar, listar, concluir, remover tarefas
  - Persistência de dados
  - Tratamento de múltiplas tarefas

- **TestFuncoesUtilitarias** (3 testes)
  - Geração de relatórios
  - Tratamento de dados faltantes

- **TestFuncoesEmail** (9 testes)
  - Envio de e-mail com/sem configuração
  - Múltiplos destinatários
  - Tratamento de erros HTTP
  - Verificação de configuração Brevo

### Executar Testes

**Todos os testes:**
```bash
python -m pytest test_main.py -v
```

**Testes específicos:**
```bash
# Apenas testes da classe GerenciadorTarefas
python -m pytest test_main.py::TestGerenciadorTarefas -v

# Apenas testes de e-mail
python -m pytest test_main.py::TestFuncoesEmail -v

# Teste específico
python -m pytest test_main.py::TestGerenciadorTarefas::test_adicionar_tarefa -v
```

**Execução silenciosa (apenas falhas):**
```bash
python -m pytest test_main.py -q
```

### Características dos Testes

- **Isolamento:** Cada teste usa arquivos temporários únicos
- **Mocking:** Testes de e-mail não fazem chamadas reais à API
- **Cobertura:** Testam casos de sucesso, erro e edge cases
- **Fixtures:** Configurações reutilizáveis via `conftest.py`

## Dependências

- **colorama** (≥0.4.6): Saída colorida no terminal
- **pytest** (≥7.4.0): Framework de testes
- **pytest-cov** (≥4.1.0): Relatórios de cobertura

*Bibliotecas padrão Python:* json, os, datetime, urllib, tempfile, unittest.mock

## Estrutura de Dados

### Formato da Tarefa
```json
{
  "id": 1,
  "descricao": "Descrição da tarefa",
  "concluida": false,
  "data_criacao": "2025-09-17 14:30:00"
}
```

### Arquivo de Persistência
As tarefas são salvas automaticamente em `tarefas.json` com encoding UTF-8.

## Solucionando Problemas

### E-mail não chega
1. Use **opção 7** para verificar configuração
2. Verifique se o remetente está verificado na Brevo
3. Confira a pasta de spam
4. Verifique se as variáveis de ambiente estão definidas

### Testes falham
1. Verifique se pytest está instalado: `pip install pytest`
2. Execute de dentro da pasta do projeto
3. Verifique se não há arquivos JSON corrompidos

### Caracteres especiais não aparecem
1. Use um terminal que suporte UTF-8
2. No Windows, configure o PowerShell: `chcp 65001`

## Licença

Projeto livre para uso educacional e pessoal.

## Contribuição

Para contribuir:
1. Execute os testes: `python -m pytest test_main.py`
2. Adicione testes para novas funcionalidades
3. Mantenha cobertura de testes alta
4. Use docstrings nas funções principais