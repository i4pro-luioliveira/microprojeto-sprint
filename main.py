"""
Sistema de Gerenciamento de Tarefas
CLI que permite adicionar, listar, concluir e remover tarefas
Dados salvos em arquivo JSON com funcionalidades de e-mail
"""

import json
import os
from datetime import datetime
from typing import List, Tuple, Dict, Any

# Imports para funcionalidades de e-mail
import urllib.request
import urllib.error

# Color output
try:
    from colorama import init as colorama_init, Fore, Style
    colorama_init(autoreset=True)
    COLOR_AVAILABLE = True
except ImportError:
    COLOR_AVAILABLE = False
    # Fallback objects para quando colorama não estiver disponível
    class _DummyColor:
        def __getattr__(self, name): return ""
    Fore = Style = _DummyColor()


class TaskManager:
    """Gerenciador principal de tarefas com persistência em JSON"""
    
    def __init__(self, arquivo: str = 'tarefas.json'):
        self.arquivo = arquivo
        self.tarefas = self._carregar_tarefas()

    def _carregar_tarefas(self) -> List[Dict[str, Any]]:
        """Carrega tarefas do arquivo JSON se existir"""
        if os.path.exists(self.arquivo):
            try:
                with open(self.arquivo, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Erro ao carregar tarefas: {e}")
                return []
        return []

    def _salvar_tarefas(self) -> None:
        """Salva tarefas no arquivo JSON"""
        try:
            with open(self.arquivo, 'w', encoding='utf-8') as f:
                json.dump(self.tarefas, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Erro ao salvar tarefas: {e}")

    def _gerar_novo_id(self) -> int:
        """Gera um novo ID único para tarefa"""
        if not self.tarefas:
            return 1
        return max(tarefa['id'] for tarefa in self.tarefas) + 1

    def adicionar_tarefa(self, descricao: str) -> None:
        """Adiciona uma nova tarefa com timestamp automático"""
        tarefa = {
            'id': self._gerar_novo_id(),
            'descricao': descricao.strip(),
            'concluida': False,
            'data_criacao': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        self.tarefas.append(tarefa)
        self._salvar_tarefas()
        Console.success(f"Tarefa '{descricao}' adicionada!")

    def listar_tarefas(self) -> None:
        """Lista todas as tarefas com formatação colorida"""
        if not self.tarefas:
            Console.warning("Nenhuma tarefa encontrada.")
            return
        
        for tarefa in self.tarefas:
            status_icon = "✓" if tarefa['concluida'] else "○"
            linha = f"{tarefa['id']}. [{status_icon}] {tarefa['descricao']}"
            
            if tarefa['concluida']:
                Console.success(linha)
            else:
                Console.info(linha)

    def concluir_tarefa(self, id_tarefa: int) -> bool:
        """Marca uma tarefa como concluída"""
        for tarefa in self.tarefas:
            if tarefa['id'] == id_tarefa:
                tarefa['concluida'] = True
                self._salvar_tarefas()
                Console.success(f"Tarefa {id_tarefa} concluída!")
                return True
        
        Console.error("Tarefa não encontrada.")
        return False

    def remover_tarefa(self, id_tarefa: int) -> bool:
        """Remove uma tarefa pelo ID"""
        tarefas_originais = len(self.tarefas)
        self.tarefas = [t for t in self.tarefas if t['id'] != id_tarefa]
        
        if len(self.tarefas) < tarefas_originais:
            self._salvar_tarefas()
            Console.highlight(f"Tarefa {id_tarefa} removida!")
            return True
        
        Console.error("Tarefa não encontrada.")
        return False

    def obter_todas_tarefas(self) -> List[Dict[str, Any]]:
        """Retorna cópia da lista de tarefas"""
        return self.tarefas.copy()


class ReportGenerator:
    """Gerador de relatórios das tarefas"""
    
    @staticmethod
    def gerar_relatorio_texto(tarefas: List[Dict[str, Any]]) -> str:
        """Gera um relatório simples em texto das tarefas"""
        if not tarefas:
            return "Nenhuma tarefa encontrada."
        
        linhas = []
        for tarefa in tarefas:
            status = "Concluída" if tarefa.get('concluida') else "Pendente"
            data_criacao = tarefa.get('data_criacao', 'N/A')
            linhas.append(
                f"{tarefa['id']}: {tarefa['descricao']} — {status} "
                f"(criada: {data_criacao})"
            )
        
        return "\n".join(linhas)

    @staticmethod
    def gerar_estatisticas(tarefas: List[Dict[str, Any]]) -> str:
        """Gera estatísticas das tarefas"""
        if not tarefas:
            return "Nenhuma estatística disponível."
        
        total = len(tarefas)
        concluidas = sum(1 for t in tarefas if t.get('concluida'))
        pendentes = total - concluidas
        
        return (
            f"\n=== ESTATÍSTICAS ===\n"
            f"Total de tarefas: {total}\n"
            f"Concluídas: {concluidas}\n"
            f"Pendentes: {pendentes}\n"
            f"Taxa de conclusão: {(concluidas/total*100):.1f}%"
        )


class EmailService:
    """Serviço de envio de e-mails via Brevo API"""
    
    @staticmethod
    def _obter_configuracao() -> Tuple[str, str, str]:
        """Obtém configurações de e-mail do ambiente"""
        api_key = os.environ.get('BREVO_API_KEY', '')
        email_from = os.environ.get('EMAIL_FROM', '')
        email_to = os.environ.get('EMAIL_TO', '')
        return api_key, email_from, email_to

    @staticmethod
    def _solicitar_destinatario() -> str:
        """Solicita destinatário interativamente se não estiver configurado"""
        try:
            return input('Digite o(s) destinatário(s) de e-mail (separe por vírgula): ').strip()
        except (EOFError, KeyboardInterrupt):
            return ''

    @staticmethod
    def _preparar_destinatarios(email_to: str) -> List[Dict[str, str]]:
        """Prepara lista de destinatários a partir de string"""
        if not email_to:
            return []
        
        emails = [e.strip() for e in email_to.split(',') if e.strip()]
        return [{"email": email} for email in emails]

    @classmethod
    def enviar_email(cls, assunto: str, corpo: str) -> Tuple[bool, str]:
        """Envia e-mail via Brevo API"""
        api_key, email_from, email_to = cls._obter_configuracao()
        
        # Validações de configuração
        if not api_key:
            return False, "BREVO_API_KEY não definido nas variáveis de ambiente"
        
        if not email_from:
            return False, "EMAIL_FROM não definido nas variáveis de ambiente"
        
        if not email_to:
            email_to = cls._solicitar_destinatario()
            if not email_to:
                return False, "EMAIL_TO não definido e não fornecido interativamente"

        # Preparar destinatários
        recipients = cls._preparar_destinatarios(email_to)
        if not recipients:
            return False, "Nenhum destinatário válido fornecido"

        # Preparar payload para API
        payload = {
            "sender": {"email": email_from},
            "to": recipients,
            "subject": assunto,
            "textContent": corpo
        }

        try:
            return cls._fazer_requisicao_brevo(payload)
        except Exception as e:
            return False, f"Erro inesperado ao enviar e-mail: {e}"

    @staticmethod
    def _fazer_requisicao_brevo(payload: Dict) -> Tuple[bool, str]:
        """Faz a requisição HTTP para a API Brevo"""
        url = "https://api.brevo.com/v3/smtp/email"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "api-key": os.environ.get('BREVO_API_KEY')
        }
        
        try:
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(url, data=data, headers=headers, method='POST')
            
            with urllib.request.urlopen(req) as response:
                response_code = response.getcode()
                response_body = response.read().decode('utf-8')
                
                if 200 <= response_code < 300:
                    try:
                        resp_data = json.loads(response_body)
                        message_id = resp_data.get('messageId', 'N/A')
                        return True, (
                            f"E-mail enviado com sucesso via Brevo (código {response_code}) "
                            f"- ID: {message_id}. Verifique caixa de spam se não chegar."
                        )
                    except json.JSONDecodeError:
                        return True, f"E-mail enviado com sucesso via Brevo (código {response_code})"
                else:
                    return False, f"Brevo retornou código {response_code}: {response_body}"
                    
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8') if e.fp else str(e)
            return False, f"Erro HTTP da API Brevo: {e.code} - {error_body}"


class BrevoConfigChecker:
    """Verificador de configuração da conta Brevo"""
    
    @staticmethod
    def verificar_configuracao() -> Tuple[bool, str]:
        """Verifica a configuração da conta Brevo e remetentes ativos"""
        api_key = os.environ.get('BREVO_API_KEY')
        if not api_key:
            return False, "BREVO_API_KEY não definido nas variáveis de ambiente"
        
        try:
            account_info = BrevoConfigChecker._obter_info_conta(api_key)
            senders_info = BrevoConfigChecker._obter_info_remetentes(api_key)
            
            relatorio = BrevoConfigChecker._gerar_relatorio_configuracao(
                account_info, senders_info
            )
            
            return True, relatorio
            
        except Exception as e:
            return False, f"Erro ao verificar configuração: {e}"

    @staticmethod
    def _obter_info_conta(api_key: str) -> Dict:
        """Obtém informações da conta Brevo"""
        url = "https://api.brevo.com/v3/account"
        headers = {"Accept": "application/json", "api-key": api_key}
        
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode('utf-8'))

    @staticmethod
    def _obter_info_remetentes(api_key: str) -> Dict:
        """Obtém informações dos remetentes verificados"""
        url = "https://api.brevo.com/v3/senders"
        headers = {"Accept": "application/json", "api-key": api_key}
        
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read().decode('utf-8'))

    @staticmethod
    def _gerar_relatorio_configuracao(account_info: Dict, senders_info: Dict) -> str:
        """Gera relatório detalhado da configuração"""
        # Informações da conta
        conta_email = account_info.get('email', 'N/A')
        plano_info = account_info.get('plan', {})
        plano = BrevoConfigChecker._extrair_tipo_plano(plano_info)
        
        # Informações dos remetentes
        senders = senders_info.get('senders', [])
        email_from = os.environ.get('EMAIL_FROM', '')
        
        # Construir relatório
        relatorio = [
            "=== CONFIGURAÇÃO BREVO ===",
            f"Conta: {conta_email}",
            f"Plano: {plano}",
            "",
            f"EMAIL_FROM configurado: {email_from}",
            "",
            "Remetentes verificados na Brevo:"
        ]
        
        remetentes_ativos = []
        if not senders:
            relatorio.append("  (Nenhum remetente configurado)")
        else:
            for sender in senders:
                if isinstance(sender, dict):
                    email = sender.get('email', 'N/A')
                    ativo = sender.get('active', False)
                    status = "ATIVO" if ativo else "INATIVO"
                    relatorio.append(f"  - {email} ({status})")
                    if ativo:
                        remetentes_ativos.append(email)
        
        # Verificação do remetente configurado
        if email_from in remetentes_ativos:
            relatorio.append(f"\n✅ {email_from} está verificado e ativo!")
        elif email_from:
            relatorio.extend([
                f"\n❌ {email_from} NÃO está verificado!",
                "SOLUÇÃO: Vá na Brevo → Senders & IP → Senders",
                f"Adicione e verifique o e-mail {email_from}"
            ])
        
        return "\n".join(relatorio)

    @staticmethod
    def _extrair_tipo_plano(plano_info) -> str:
        """Extrai o tipo de plano da resposta da API"""
        if isinstance(plano_info, dict):
            return plano_info.get('type', 'N/A')
        elif isinstance(plano_info, list) and plano_info:
            primeiro_plano = plano_info[0]
            if isinstance(primeiro_plano, dict):
                return primeiro_plano.get('type', 'N/A')
            return str(primeiro_plano)
        return str(plano_info)


class Console:
    """Utilitários para saída colorida no console"""
    
    @staticmethod
    def success(message: str) -> None:
        """Imprime mensagem de sucesso em verde"""
        if COLOR_AVAILABLE:
            print(Fore.GREEN + message)
        else:
            print(message)

    @staticmethod
    def error(message: str) -> None:
        """Imprime mensagem de erro em vermelho"""
        if COLOR_AVAILABLE:
            print(Fore.RED + message)
        else:
            print(f"ERRO: {message}")

    @staticmethod
    def warning(message: str) -> None:
        """Imprime mensagem de aviso em amarelo"""
        if COLOR_AVAILABLE:
            print(Fore.YELLOW + message)
        else:
            print(f"AVISO: {message}")

    @staticmethod
    def info(message: str) -> None:
        """Imprime mensagem informativa em ciano"""
        if COLOR_AVAILABLE:
            print(Fore.CYAN + message)
        else:
            print(message)

    @staticmethod
    def highlight(message: str) -> None:
        """Imprime mensagem destacada em magenta"""
        if COLOR_AVAILABLE:
            print(Fore.MAGENTA + message)
        else:
            print(message)

    @staticmethod
    def header(message: str) -> None:
        """Imprime cabeçalho em branco brilhante"""
        if COLOR_AVAILABLE:
            print(Fore.WHITE + Style.BRIGHT + message)
        else:
            print(f"=== {message} ===")


class MenuInterface:
    """Interface de menu para interação com o usuário"""
    
    def __init__(self):
        self.task_manager = TaskManager()
        self.opcoes = {
            '1': self._adicionar_tarefa,
            '2': self._listar_tarefas,
            '3': self._concluir_tarefa,
            '4': self._remover_tarefa,
            '5': self._sair,
            '6': self._enviar_relatorio,
            '7': self._verificar_configuracao
        }

    def executar(self) -> None:
        """Loop principal do menu"""
        while True:
            self._mostrar_menu()
            opcao = input("\nEscolha uma opção: ").strip()
            
            if opcao in self.opcoes:
                if self.opcoes[opcao]():  # Se retornar True, sair
                    break
            else:
                Console.error("Opção inválida.")

    def _mostrar_menu(self) -> None:
        """Exibe o menu principal"""
        Console.header("\n=== GERENCIADOR DE TAREFAS ===")
        opcoes_menu = [
            "1. Adicionar tarefa",
            "2. Listar tarefas",
            "3. Concluir tarefa",
            "4. Remover tarefa",
            "5. Sair",
            "6. Enviar relatório por e-mail",
            "7. Verificar configuração Brevo"
        ]
        
        for opcao in opcoes_menu:
            Console.warning(opcao)

    def _adicionar_tarefa(self) -> bool:
        """Adiciona uma nova tarefa"""
        descricao = input("Digite a descrição da tarefa: ").strip()
        if descricao:
            self.task_manager.adicionar_tarefa(descricao)
        else:
            Console.error("Descrição não pode estar vazia.")
        return False

    def _listar_tarefas(self) -> bool:
        """Lista todas as tarefas"""
        self.task_manager.listar_tarefas()
        return False

    def _concluir_tarefa(self) -> bool:
        """Marca uma tarefa como concluída"""
        try:
            id_tarefa = int(input("Digite o ID da tarefa: "))
            self.task_manager.concluir_tarefa(id_tarefa)
        except ValueError:
            Console.error("ID inválido. Digite um número.")
        return False

    def _remover_tarefa(self) -> bool:
        """Remove uma tarefa"""
        try:
            id_tarefa = int(input("Digite o ID da tarefa: "))
            self.task_manager.remover_tarefa(id_tarefa)
        except ValueError:
            Console.error("ID inválido. Digite um número.")
        return False

    def _sair(self) -> bool:
        """Sai do programa"""
        Console.info("Saindo...")
        return True

    def _enviar_relatorio(self) -> bool:
        """Envia relatório por e-mail"""
        tarefas = self.task_manager.obter_todas_tarefas()
        relatorio = ReportGenerator.gerar_relatorio_texto(tarefas)
        
        if not tarefas:
            Console.warning("Nenhuma tarefa para enviar no relatório.")
            return False
        
        # Adicionar estatísticas ao relatório
        estatisticas = ReportGenerator.gerar_estatisticas(tarefas)
        relatorio_completo = f"{relatorio}\n{estatisticas}"
        
        sucesso, mensagem = EmailService.enviar_email('Relatório de Tarefas', relatorio_completo)
        
        if sucesso:
            Console.success(mensagem)
        else:
            Console.error(f"Falha ao enviar relatório: {mensagem}")
        
        return False

    def _verificar_configuracao(self) -> bool:
        """Verifica configuração do Brevo"""
        sucesso, relatorio = BrevoConfigChecker.verificar_configuracao()
        
        if sucesso:
            Console.info(relatorio)
        else:
            Console.error(f"Erro: {relatorio}")
        
        return False


# Manter compatibilidade com versões antigas
GerenciadorTarefas = TaskManager
gerar_relatorio = ReportGenerator.gerar_relatorio_texto
enviar_email_brevo = EmailService.enviar_email
verificar_configuracao_brevo = BrevoConfigChecker.verificar_configuracao


def main():
    """Função principal do programa"""
    try:
        menu = MenuInterface()
        menu.executar()
    except KeyboardInterrupt:
        Console.info("\nPrograma interrompido pelo usuário.")
    except Exception as e:
        Console.error(f"Erro inesperado: {e}")


if __name__ == "__main__":
    main()