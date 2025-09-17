"""
Configurações globais para os testes pytest
"""
import pytest
import os
import tempfile
import json
from unittest.mock import patch


@pytest.fixture
def temp_json_file():
    """Fixture que cria um arquivo JSON temporário para testes"""
    temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
    temp_file.close()
    yield temp_file.name
    # Limpeza: remover arquivo após o teste
    if os.path.exists(temp_file.name):
        os.unlink(temp_file.name)


@pytest.fixture
def sample_tasks():
    """Fixture com tarefas de exemplo para testes"""
    return [
        {
            "id": 1,
            "descricao": "Tarefa de teste 1",
            "concluida": False,
            "data_criacao": "2025-09-17 10:00:00"
        },
        {
            "id": 2,
            "descricao": "Tarefa de teste 2",
            "concluida": True,
            "data_criacao": "2025-09-17 11:00:00"
        },
        {
            "id": 3,
            "descricao": "Tarefa de teste 3",
            "concluida": False,
            "data_criacao": "2025-09-17 12:00:00"
        }
    ]


@pytest.fixture
def mock_brevo_env():
    """Fixture que simula variáveis de ambiente para Brevo"""
    env_vars = {
        'BREVO_API_KEY': 'xkeysib-test-key-12345',
        'EMAIL_FROM': 'test@exemplo.com',
        'EMAIL_TO': 'dest@exemplo.com'
    }
    with patch.dict(os.environ, env_vars, clear=True):
        yield env_vars


@pytest.fixture
def json_file_with_tasks(temp_json_file, sample_tasks):
    """Fixture que cria um arquivo JSON com tarefas pré-definidas"""
    with open(temp_json_file, 'w', encoding='utf-8') as f:
        json.dump(sample_tasks, f, indent=2, ensure_ascii=False)
    return temp_json_file


# Configurações globais do pytest
def pytest_configure(config):
    """Configuração global executada antes dos testes"""
    # Adicionar marcadores customizados
    config.addinivalue_line(
        "markers", "integration: marca testes de integração que podem ser mais lentos"
    )
    config.addinivalue_line(
        "markers", "unit: marca testes unitários rápidos"
    )
    config.addinivalue_line(
        "markers", "email: marca testes relacionados ao envio de e-mail"
    )


# Hook para imprimir informações extras nos testes
def pytest_runtest_setup(item):
    """Executado antes de cada teste"""
    # Pode ser usado para setup global se necessário
    pass


def pytest_runtest_teardown(item):
    """Executado após cada teste"""
    # Pode ser usado para limpeza global se necessário
    pass