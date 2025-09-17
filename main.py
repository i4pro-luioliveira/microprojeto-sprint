# Sistema de Gerenciamento de Tarefas
# CLI que permite adicionar, listar, concluir e remover tarefas
# Dados salvos em arquivo JSON
import json
import os
from datetime import datetime
import os
from typing import List

# Color output
try:
    from colorama import init as colorama_init, Fore, Style
    colorama_init(autoreset=True)
    COLOR_AVAILABLE = True
except Exception:
    # colorama not installed; fallback to plain text
    COLOR_AVAILABLE = False

class GerenciadorTarefas:
    def __init__(self, arquivo='tarefas.json'):
        self.arquivo = arquivo
        self.tarefas = self.carregar_tarefas()

    def carregar_tarefas(self):
        if os.path.exists(self.arquivo):
            with open(self.arquivo, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    def salvar_tarefas(self):
        with open(self.arquivo, 'w', encoding='utf-8') as f:
            json.dump(self.tarefas, f, indent=2, ensure_ascii=False)

    def adicionar_tarefa(self, descricao):
        tarefa = {
            'id': len(self.tarefas) + 1,
            'descricao': descricao,
            'concluida': False,
            'data_criacao': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        self.tarefas.append(tarefa)
        self.salvar_tarefas()
        print(f"Tarefa '{descricao}' adicionada!")

    def listar_tarefas(self):
        if not self.tarefas:
            msg = "Nenhuma tarefa encontrada."
            if COLOR_AVAILABLE:
                print(Fore.YELLOW + msg)
            else:
                print(msg)
            return
        
        for tarefa in self.tarefas:
            status = "✓" if tarefa['concluida'] else "○"
            linha = f"{tarefa['id']}. [{status}] {tarefa['descricao']}"
            if tarefa.get('concluida') and COLOR_AVAILABLE:
                print(Fore.GREEN + linha)
            elif not tarefa.get('concluida') and COLOR_AVAILABLE:
                print(Fore.CYAN + linha)
            else:
                print(linha)

    def concluir_tarefa(self, id_tarefa):
        for tarefa in self.tarefas:
            if tarefa['id'] == id_tarefa:
                tarefa['concluida'] = True
                self.salvar_tarefas()
                print(f"Tarefa {id_tarefa} concluída!")
                return
        print("Tarefa não encontrada.")

    def remover_tarefa(self, id_tarefa):
        self.tarefas = [t for t in self.tarefas if t['id'] != id_tarefa]
        self.salvar_tarefas()
        msg = f"Tarefa {id_tarefa} removida!"
        if COLOR_AVAILABLE:
            print(Fore.MAGENTA + msg)
        else:
            print(msg)


def gerar_relatorio(tarefas: List[dict]) -> str:
    """Gera um relatório simples em texto das tarefas."""
    linhas = []
    for t in tarefas:
        status = "Concluída" if t.get('concluida') else "Pendente"
        linhas.append(f"{t['id']}: {t['descricao']} — {status} (criada: {t.get('data_criacao')})")
    return "\n".join(linhas)


def verificar_configuracao_brevo() -> tuple[bool, str]:
    """Verifica a configuração da conta Brevo e remetentes ativos."""
    api_key = os.environ.get('BREVO_API_KEY')
    email_from = os.environ.get('EMAIL_FROM')
    
    if not api_key:
        return False, "BREVO_API_KEY não definido"
    
    try:
        import urllib.request
        import json
        
        # Verificar conta
        url = "https://api.brevo.com/v3/account"
        headers = {
            "Accept": "application/json",
            "api-key": api_key
        }
        
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode('utf-8'))
            conta_email = data.get('email', 'N/A')
            # Corrigir acesso ao plano - pode ser lista ou dict
            plano_info = data.get('plan', {})
            if isinstance(plano_info, dict):
                plano = plano_info.get('type', 'N/A')
            elif isinstance(plano_info, list) and plano_info:
                plano = plano_info[0].get('type', 'N/A') if isinstance(plano_info[0], dict) else str(plano_info[0])
            else:
                plano = str(plano_info)
            
        # Verificar remetentes
        url = "https://api.brevo.com/v3/senders"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode('utf-8'))
            senders = data.get('senders', [])
            
        # Montar relatório
        relatorio = f"=== CONFIGURAÇÃO BREVO ===\n"
        relatorio += f"Conta: {conta_email}\n"
        relatorio += f"Plano: {plano}\n\n"
        relatorio += f"EMAIL_FROM configurado: {email_from}\n\n"
        relatorio += f"Remetentes verificados na Brevo:\n"
        
        if not senders:
            relatorio += "  (Nenhum remetente configurado)\n"
        
        remetentes_ativos = []
        for sender in senders:
            if isinstance(sender, dict):
                email = sender.get('email', 'N/A')
                ativo = sender.get('active', False)
                status = "ATIVO" if ativo else "INATIVO"
                relatorio += f"  - {email} ({status})\n"
                if ativo:
                    remetentes_ativos.append(email)
            else:
                relatorio += f"  - {sender} (formato inválido)\n"
        
        if email_from in remetentes_ativos:
            relatorio += f"\n✅ {email_from} está verificado e ativo!"
        else:
            relatorio += f"\n❌ {email_from} NÃO está verificado!"
            relatorio += f"\nSOLUÇÃO: Vá na Brevo → Senders & IP → Senders"
            relatorio += f"\nAdicione e verifique o e-mail {email_from}"
        
        return True, relatorio
        
    except Exception as e:
        return False, f"Erro ao verificar configuração: {e}"


def enviar_email_brevo(assunto: str, corpo: str) -> tuple[bool, str]:
    """Tenta enviar um e-mail via Brevo (ex-Sendinblue). Lê BREVO_API_KEY, EMAIL_FROM e EMAIL_TO do ambiente.
    Retorna (sucesso: bool, mensagem: str) indicando resultado e detalhes do erro.
    """
    api_key = os.environ.get('BREVO_API_KEY')
    email_from = os.environ.get('EMAIL_FROM')
    email_to = os.environ.get('EMAIL_TO')

    # Se não houver destinatário nas variáveis de ambiente, perguntar interativamente
    if not email_to:
        try:
            email_to = input('Digite o(s) destinatário(s) de e-mail (separe por vírgula): ').strip()
        except Exception:
            email_to = ''

    # Verificar configurações necessárias
    if not api_key:
        return False, "BREVO_API_KEY não definido"
    if not email_from:
        return False, "EMAIL_FROM não definido"
    if not email_to:
        return False, "EMAIL_TO não definido e não fornecido interativamente"

    # Aceitar múltiplos destinatários separados por vírgula
    if isinstance(email_to, str):
        recipients = [{"email": e.strip()} for e in email_to.split(',') if e.strip()]
    else:
        recipients = [{"email": e} for e in email_to if e]

    if not recipients:
        return False, "Nenhum destinatário válido fornecido"

    # Preparar dados para API da Brevo
    import json
    try:
        import urllib.request
        import urllib.parse
    except ImportError as e:
        return False, f"Módulos urllib não disponíveis: {e}"

    payload = {
        "sender": {"email": email_from},
        "to": recipients,
        "subject": assunto,
        "textContent": corpo
    }

    try:
        # Fazer requisição para API da Brevo
        url = "https://api.brevo.com/v3/smtp/email"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "api-key": api_key
        }
        
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method='POST')
        
        with urllib.request.urlopen(req) as response:
            response_code = response.getcode()
            response_body = response.read().decode('utf-8')
            
            if 200 <= response_code < 300:
                # Tentar extrair messageId da resposta para debug
                try:
                    import json as json_lib
                    resp_data = json_lib.loads(response_body)
                    message_id = resp_data.get('messageId', 'N/A')
                    return True, f"E-mail enviado com sucesso via Brevo (código {response_code}) - ID: {message_id}. Verifique caixa de spam se não chegar em alguns minutos."
                except:
                    return True, f"E-mail enviado com sucesso via Brevo (código {response_code}). Verifique caixa de spam se não chegar em alguns minutos."
            else:
                return False, f"Brevo retornou código {response_code}: {response_body}"
                
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else str(e)
        return False, f"Erro HTTP da API Brevo: {e.code} - {error_body}"
    except Exception as e:
        return False, f"Erro ao enviar e-mail via Brevo: {e}"

def main():
    gerenciador = GerenciadorTarefas()
    
    while True:
        header = "=== GERENCIADOR DE TAREFAS ==="
        if COLOR_AVAILABLE:
            print('\n' + Fore.WHITE + Style.BRIGHT + header)
            print(Fore.YELLOW + "1. Adicionar tarefa")
            print(Fore.YELLOW + "2. Listar tarefas")
            print(Fore.YELLOW + "3. Concluir tarefa")
            print(Fore.YELLOW + "4. Remover tarefa")
            print(Fore.YELLOW + "5. Sair")
            print(Fore.YELLOW + "6. Enviar relatório por e-mail")
            print(Fore.YELLOW + "7. Verificar configuração Brevo")
        else:
            print('\n' + header)
            print("1. Adicionar tarefa")
            print("2. Listar tarefas")
            print("3. Concluir tarefa")
            print("4. Remover tarefa")
            print("5. Sair")
            print("6. Enviar relatório por e-mail")
            print("7. Verificar configuração Brevo")
        
        opcao = input("\nEscolha uma opção: ")
        
        if opcao == '1':
            descricao = input("Digite a descrição da tarefa: ")
            gerenciador.adicionar_tarefa(descricao)
        
        elif opcao == '2':
            gerenciador.listar_tarefas()
        
        elif opcao == '3':
            try:
                id_tarefa = int(input("Digite o ID da tarefa: "))
                gerenciador.concluir_tarefa(id_tarefa)
            except ValueError:
                print("ID inválido.")
        
        elif opcao == '4':
            try:
                id_tarefa = int(input("Digite o ID da tarefa: "))
                gerenciador.remover_tarefa(id_tarefa)
            except ValueError:
                print("ID inválido.")
        
        elif opcao == '5':
            print("Saindo...")
            break
        
        elif opcao == '6':
            relatorio = gerar_relatorio(gerenciador.tarefas)
            sucesso, mensagem = enviar_email_brevo('Relatório de Tarefas', relatorio)
            if sucesso:
                if COLOR_AVAILABLE:
                    print(Fore.GREEN + mensagem)
                else:
                    print(mensagem)
            else:
                if COLOR_AVAILABLE:
                    print(Fore.RED + f"Falha ao enviar relatório: {mensagem}")
                else:
                    print(f"Falha ao enviar relatório: {mensagem}")
        
        elif opcao == '7':
            sucesso, relatorio_config = verificar_configuracao_brevo()
            if sucesso:
                if COLOR_AVAILABLE:
                    print(Fore.CYAN + relatorio_config)
                else:
                    print(relatorio_config)
            else:
                if COLOR_AVAILABLE:
                    print(Fore.RED + f"Erro: {relatorio_config}")
                else:
                    print(f"Erro: {relatorio_config}")
        
        else:
            print("Opção inválida.")

if __name__ == "__main__":
    main()