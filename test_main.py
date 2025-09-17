import pytest
import json
import os
import tempfile
from unittest.mock import patch, mock_open, MagicMock
from datetime import datetime
import urllib.request
import urllib.error

# Importar as classes e funções do arquivo principal
import sys
sys.path.insert(0, '.')
from main import GerenciadorTarefas, gerar_relatorio, enviar_email_brevo, verificar_configuracao_brevo


class TestGerenciadorTarefas:
    """Testes para a classe GerenciadorTarefas"""
    
    def setup_method(self):
        """Configuração executada antes de cada teste"""
        # Usar arquivo temporário para testes (que não existe ainda)
        self.temp_file = tempfile.NamedTemporaryFile(delete=True)
        self.arquivo_teste = self.temp_file.name
        self.temp_file.close()  # Fechar e deletar o arquivo
        # Agora o arquivo não existe, como esperado pelo GerenciadorTarefas
        self.gerenciador = GerenciadorTarefas(arquivo=self.arquivo_teste)
    
    def teardown_method(self):
        """Limpeza executada após cada teste"""
        # Remover arquivo temporário
        if os.path.exists(self.arquivo_teste):
            os.unlink(self.arquivo_teste)
    
    def test_inicializacao_arquivo_inexistente(self):
        """Testa inicialização quando arquivo não existe"""
        arquivo_inexistente = 'arquivo_que_nao_existe.json'
        gerenciador = GerenciadorTarefas(arquivo=arquivo_inexistente)
        assert gerenciador.tarefas == []
        assert gerenciador.arquivo == arquivo_inexistente
    
    def test_inicializacao_arquivo_existente(self):
        """Testa inicialização quando arquivo já existe com dados"""
        # Criar arquivo com dados de teste
        tarefas_teste = [
            {"id": 1, "descricao": "Teste", "concluida": False, "data_criacao": "2025-09-17 10:00:00"}
        ]
        with open(self.arquivo_teste, 'w', encoding='utf-8') as f:
            json.dump(tarefas_teste, f)
        
        gerenciador = GerenciadorTarefas(arquivo=self.arquivo_teste)
        assert len(gerenciador.tarefas) == 1
        assert gerenciador.tarefas[0]['descricao'] == 'Teste'
    
    def test_adicionar_tarefa(self, capsys):
        """Testa adição de nova tarefa"""
        descricao = "Nova tarefa de teste"
        self.gerenciador.adicionar_tarefa(descricao)
        
        # Verificar se tarefa foi adicionada
        assert len(self.gerenciador.tarefas) == 1
        tarefa = self.gerenciador.tarefas[0]
        assert tarefa['descricao'] == descricao
        assert tarefa['concluida'] == False
        assert tarefa['id'] == 1
        assert 'data_criacao' in tarefa
        
        # Verificar output
        captured = capsys.readouterr()
        assert f"Tarefa '{descricao}' adicionada!" in captured.out
        
        # Verificar se arquivo foi salvo
        with open(self.arquivo_teste, 'r', encoding='utf-8') as f:
            dados_salvos = json.load(f)
        assert len(dados_salvos) == 1
        assert dados_salvos[0]['descricao'] == descricao
    
    def test_adicionar_multiplas_tarefas(self):
        """Testa adição de múltiplas tarefas com IDs sequenciais"""
        self.gerenciador.adicionar_tarefa("Tarefa 1")
        self.gerenciador.adicionar_tarefa("Tarefa 2")
        self.gerenciador.adicionar_tarefa("Tarefa 3")
        
        assert len(self.gerenciador.tarefas) == 3
        assert self.gerenciador.tarefas[0]['id'] == 1
        assert self.gerenciador.tarefas[1]['id'] == 2
        assert self.gerenciador.tarefas[2]['id'] == 3
    
    def test_listar_tarefas_vazia(self, capsys):
        """Testa listagem quando não há tarefas"""
        self.gerenciador.listar_tarefas()
        
        captured = capsys.readouterr()
        assert "Nenhuma tarefa encontrada." in captured.out
    
    def test_listar_tarefas_com_dados(self, capsys):
        """Testa listagem com tarefas existentes"""
        self.gerenciador.adicionar_tarefa("Tarefa não concluída")
        self.gerenciador.adicionar_tarefa("Tarefa concluída")
        self.gerenciador.concluir_tarefa(2)
        
        # Capturar saída antes da listagem
        capsys.readouterr()  # Limpar buffer
        
        self.gerenciador.listar_tarefas()
        captured = capsys.readouterr()
        
        # Verificar que ambas as tarefas aparecem
        assert "1. [○] Tarefa não concluída" in captured.out
        assert "2. [✓] Tarefa concluída" in captured.out
    
    def test_concluir_tarefa_existente(self, capsys):
        """Testa conclusão de tarefa existente"""
        self.gerenciador.adicionar_tarefa("Tarefa para concluir")
        
        # Limpar buffer de saída
        capsys.readouterr()
        
        self.gerenciador.concluir_tarefa(1)
        
        # Verificar se tarefa foi marcada como concluída
        assert self.gerenciador.tarefas[0]['concluida'] == True
        
        # Verificar output
        captured = capsys.readouterr()
        assert "Tarefa 1 concluída!" in captured.out
    
    def test_concluir_tarefa_inexistente(self, capsys):
        """Testa tentativa de concluir tarefa que não existe"""
        self.gerenciador.concluir_tarefa(999)
        
        captured = capsys.readouterr()
        assert "Tarefa não encontrada." in captured.out
    
    def test_remover_tarefa(self, capsys):
        """Testa remoção de tarefa"""
        self.gerenciador.adicionar_tarefa("Tarefa 1")
        self.gerenciador.adicionar_tarefa("Tarefa 2")
        self.gerenciador.adicionar_tarefa("Tarefa 3")
        
        # Limpar buffer
        capsys.readouterr()
        
        # Remover tarefa do meio
        self.gerenciador.remover_tarefa(2)
        
        # Verificar que tarefa foi removida
        assert len(self.gerenciador.tarefas) == 2
        descricoes = [t['descricao'] for t in self.gerenciador.tarefas]
        assert "Tarefa 1" in descricoes
        assert "Tarefa 2" not in descricoes
        assert "Tarefa 3" in descricoes
        
        # Verificar output
        captured = capsys.readouterr()
        assert "Tarefa 2 removida!" in captured.out
    
    def test_persistencia_dados(self):
        """Testa se os dados são persistidos corretamente"""
        # Adicionar tarefas
        self.gerenciador.adicionar_tarefa("Tarefa persistida")
        self.gerenciador.concluir_tarefa(1)
        
        # Criar novo gerenciador com mesmo arquivo
        novo_gerenciador = GerenciadorTarefas(arquivo=self.arquivo_teste)
        
        # Verificar se dados foram carregados
        assert len(novo_gerenciador.tarefas) == 1
        assert novo_gerenciador.tarefas[0]['descricao'] == "Tarefa persistida"
        assert novo_gerenciador.tarefas[0]['concluida'] == True


class TestFuncoesUtilitarias:
    """Testes para funções utilitárias"""
    
    def test_gerar_relatorio_vazio(self):
        """Testa geração de relatório com lista vazia"""
        relatorio = gerar_relatorio([])
        assert relatorio == ""
    
    def test_gerar_relatorio_com_dados(self):
        """Testa geração de relatório com tarefas"""
        tarefas = [
            {"id": 1, "descricao": "Tarefa pendente", "concluida": False, "data_criacao": "2025-09-17 10:00:00"},
            {"id": 2, "descricao": "Tarefa concluída", "concluida": True, "data_criacao": "2025-09-17 11:00:00"}
        ]
        
        relatorio = gerar_relatorio(tarefas)
        
        assert "1: Tarefa pendente — Pendente (criada: 2025-09-17 10:00:00)" in relatorio
        assert "2: Tarefa concluída — Concluída (criada: 2025-09-17 11:00:00)" in relatorio
    
    def test_gerar_relatorio_dados_faltando(self):
        """Testa geração de relatório com dados opcionais faltando"""
        tarefas = [
            {"id": 1, "descricao": "Tarefa sem data"}  # Faltam 'concluida' e 'data_criacao'
        ]
        
        relatorio = gerar_relatorio(tarefas)
        
        assert "1: Tarefa sem data — Pendente (criada: None)" in relatorio


class TestFuncoesEmail:
    """Testes para funções de e-mail e configuração Brevo"""
    
    @patch.dict(os.environ, {}, clear=True)
    def test_enviar_email_sem_api_key(self):
        """Testa envio sem API key definida"""
        sucesso, mensagem = enviar_email_brevo("Teste", "Corpo teste")
        assert sucesso == False
        assert "BREVO_API_KEY não definido" in mensagem
    
    @patch.dict(os.environ, {'BREVO_API_KEY': 'test-key'}, clear=True)
    def test_enviar_email_sem_email_from(self):
        """Testa envio sem EMAIL_FROM definido"""
        sucesso, mensagem = enviar_email_brevo("Teste", "Corpo teste")
        assert sucesso == False
        assert "EMAIL_FROM não definido" in mensagem
    
    @patch.dict(os.environ, {
        'BREVO_API_KEY': 'test-key',
        'EMAIL_FROM': 'test@exemplo.com'
    }, clear=True)
    @patch('builtins.input', return_value='')
    def test_enviar_email_sem_destinatario(self, mock_input):
        """Testa envio sem destinatário"""
        sucesso, mensagem = enviar_email_brevo("Teste", "Corpo teste")
        assert sucesso == False
        assert "EMAIL_TO não definido e não fornecido interativamente" in mensagem
    
    @patch.dict(os.environ, {
        'BREVO_API_KEY': 'test-key',
        'EMAIL_FROM': 'test@exemplo.com',
        'EMAIL_TO': 'dest@exemplo.com'
    }, clear=True)
    @patch('urllib.request.urlopen')
    def test_enviar_email_sucesso(self, mock_urlopen):
        """Testa envio bem-sucedido"""
        # Mock da resposta da API
        mock_response = MagicMock()
        mock_response.getcode.return_value = 201
        mock_response.read.return_value = b'{"messageId": "test-id"}'
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response
        
        sucesso, mensagem = enviar_email_brevo("Teste", "Corpo teste")
        
        assert sucesso == True
        assert "E-mail enviado com sucesso via Brevo (código 201)" in mensagem
        assert "ID: test-id" in mensagem
    
    @patch.dict(os.environ, {
        'BREVO_API_KEY': 'test-key',
        'EMAIL_FROM': 'test@exemplo.com',
        'EMAIL_TO': 'dest1@exemplo.com, dest2@exemplo.com'
    }, clear=True)
    @patch('urllib.request.urlopen')
    def test_enviar_email_multiplos_destinatarios(self, mock_urlopen):
        """Testa envio para múltiplos destinatários"""
        mock_response = MagicMock()
        mock_response.getcode.return_value = 202
        mock_response.read.return_value = b'{"messageId": "test-id-multi"}'
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response
        
        sucesso, mensagem = enviar_email_brevo("Teste Multi", "Corpo teste")
        
        assert sucesso == True
        assert "202" in mensagem
        
        # Verificar se a requisição foi feita corretamente
        mock_urlopen.assert_called_once()
        call_args = mock_urlopen.call_args[0][0]  # Primeiro argumento da chamada
        
        # Verificar se os dados contêm múltiplos destinatários
        request_data = call_args.data.decode('utf-8')
        request_json = json.loads(request_data)
        assert len(request_json['to']) == 2
        assert request_json['to'][0]['email'] == 'dest1@exemplo.com'
        assert request_json['to'][1]['email'] == 'dest2@exemplo.com'
    
    @patch.dict(os.environ, {
        'BREVO_API_KEY': 'test-key',
        'EMAIL_FROM': 'test@exemplo.com',
        'EMAIL_TO': 'dest@exemplo.com'
    }, clear=True)
    @patch('urllib.request.urlopen')
    def test_enviar_email_erro_http(self, mock_urlopen):
        """Testa tratamento de erro HTTP"""
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url='test-url', code=400, msg='Bad Request', hdrs={}, fp=None
        )
        
        sucesso, mensagem = enviar_email_brevo("Teste Erro", "Corpo teste")
        
        assert sucesso == False
        assert "Erro HTTP da API Brevo: 400" in mensagem
    
    @patch.dict(os.environ, {'BREVO_API_KEY': 'test-key'}, clear=True)
    @patch('urllib.request.urlopen')
    def test_verificar_configuracao_brevo_sucesso(self, mock_urlopen):
        """Testa verificação de configuração bem-sucedida"""
        # Mock para chamada /account
        mock_account_response = MagicMock()
        mock_account_response.getcode.return_value = 200
        mock_account_response.read.return_value = json.dumps({
            "email": "user@test.com",
            "plan": {"type": "free"}
        }).encode('utf-8')
        mock_account_response.__enter__.return_value = mock_account_response
        
        # Mock para chamada /senders
        mock_senders_response = MagicMock()
        mock_senders_response.getcode.return_value = 200
        mock_senders_response.read.return_value = json.dumps({
            "senders": [
                {"email": "sender1@test.com", "active": True},
                {"email": "sender2@test.com", "active": False}
            ]
        }).encode('utf-8')
        mock_senders_response.__enter__.return_value = mock_senders_response
        
        # Configurar mock para retornar diferentes respostas para URLs diferentes
        def mock_urlopen_side_effect(request):
            if 'account' in request.full_url:
                return mock_account_response
            elif 'senders' in request.full_url:
                return mock_senders_response
            else:
                raise ValueError(f"URL não esperada: {request.full_url}")
        
        mock_urlopen.side_effect = mock_urlopen_side_effect
        
        sucesso, relatorio = verificar_configuracao_brevo()
        
        assert sucesso == True
        assert "user@test.com" in relatorio
        assert "free" in relatorio
        assert "sender1@test.com (ATIVO)" in relatorio
        assert "sender2@test.com (INATIVO)" in relatorio
    
    @patch.dict(os.environ, {}, clear=True)
    def test_verificar_configuracao_sem_api_key(self):
        """Testa verificação sem API key"""
        sucesso, mensagem = verificar_configuracao_brevo()
        assert sucesso == False
        assert "BREVO_API_KEY não definido" in mensagem
    
    @patch.dict(os.environ, {
        'BREVO_API_KEY': 'test-key',
        'EMAIL_FROM': 'sender1@test.com'
    }, clear=True)
    @patch('urllib.request.urlopen')
    def test_verificar_configuracao_remetente_ativo(self, mock_urlopen):
        """Testa verificação com remetente ativo"""
        # Mock similar ao anterior mas testando especificamente se EMAIL_FROM está ativo
        mock_account_response = MagicMock()
        mock_account_response.getcode.return_value = 200
        mock_account_response.read.return_value = json.dumps({
            "email": "user@test.com",
            "plan": {"type": "premium"}
        }).encode('utf-8')
        mock_account_response.__enter__.return_value = mock_account_response
        
        mock_senders_response = MagicMock()
        mock_senders_response.getcode.return_value = 200
        mock_senders_response.read.return_value = json.dumps({
            "senders": [
                {"email": "sender1@test.com", "active": True}
            ]
        }).encode('utf-8')
        mock_senders_response.__enter__.return_value = mock_senders_response
        
        def mock_urlopen_side_effect(request):
            if 'account' in request.full_url:
                return mock_account_response
            elif 'senders' in request.full_url:
                return mock_senders_response
            else:
                raise ValueError(f"URL não esperada: {request.full_url}")
        
        mock_urlopen.side_effect = mock_urlopen_side_effect
        
        sucesso, relatorio = verificar_configuracao_brevo()
        
        assert sucesso == True
        assert "✅ sender1@test.com está verificado e ativo!" in relatorio


if __name__ == '__main__':
    pytest.main([__file__])