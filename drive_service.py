import os
import pickle
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Escopo de acesso total para criar pastas e fazer upload de arquivos
SCOPES = ['https://www.googleapis.com/auth/drive']

CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.pickle"

def obter_servico_drive():
    """
    Autentica o usuário e retorna o cliente do Google Drive API.
    Salva o token do usuário para evitar logins subsequentes.
    Se 'credentials.json' não existir, retorna None.
    """
    creds = None
    
    # 1. Carregar token existente
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
            
    # 2. Se não houver credenciais válidas, realizar login
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None
                
        if not creds:
            # Verifica se o arquivo de credenciais do Google Cloud foi fornecido
            if not os.path.exists(CREDENTIALS_FILE):
                print(f"ATENÇÃO: '{CREDENTIALS_FILE}' não encontrado. A integração com o Google Drive está desativada.")
                return None
                
            try:
                flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
                # O parâmetro port=0 escolhe uma porta livre automaticamente no dispositivo
                creds = flow.run_local_server(port=0, prompt='consent')
            except Exception as e:
                print(f"Erro ao iniciar fluxo de autenticação: {e}")
                return None
                
        # Salvar as credenciais para o próximo uso
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
            
    try:
        # Build do serviço Google Drive v3
        service = build('drive', 'v3', credentials=creds)
        return service
    except Exception as e:
        print(f"Erro ao criar cliente do Google Drive: {e}")
        return None

def criar_pasta(service, nome_pasta, parent_id=None):
    """
    Cria uma pasta no Google Drive e retorna o ID da pasta criada.
    """
    if not service:
        return None
        
    metadata = {
        'name': nome_pasta,
        'mimeType': 'application/vnd.google-apps.folder'
    }
    
    if parent_id:
        metadata['parents'] = [parent_id]
        
    try:
        folder = service.files().create(body=metadata, fields='id').execute()
        return folder.get('id')
    except Exception as e:
        print(f"Erro ao criar pasta '{nome_pasta}' no Drive: {e}")
        return None

def upload_arquivo(service, caminho_local, nome_destino, parent_id):
    """
    Faz o upload de um arquivo local para uma pasta específica no Google Drive.
    """
    if not service or not os.path.exists(caminho_local):
        return False
        
    metadata = {
        'name': nome_destino,
        'parents': [parent_id]
    }
    
    # Determinar mimeType básico para imagens
    mime_type = 'image/jpeg'
    if caminho_local.lower().endswith('.png'):
        mime_type = 'image/png'
        
    try:
        media = MediaFileUpload(caminho_local, mimetype=mime_type, resumable=True)
        file = service.files().create(body=metadata, media_body=media, fields='id').execute()
        return file.get('id') is not None
    except Exception as e:
        print(f"Erro no upload de '{caminho_local}' para o Drive: {e}")
        return False

def listar_pastas(service):
    """
    Retorna uma lista de todas as pastas da raiz do Google Drive para seleção.
    """
    if not service:
        return []
        
    try:
        query = "mimeType = 'application/vnd.google-apps.folder' and trashed = false"
        results = service.files().list(q=query, fields="files(id, name)", pageSize=100).execute()
        return results.get('files', [])
    except Exception as e:
        print(f"Erro ao listar pastas do Drive: {e}")
        return []

def esta_conectado():
    """Verifica se há um token de autenticação ativo salvo localmente."""
    if os.path.exists(TOKEN_FILE):
        return True
    return False

def limpar_login():
    """Limpa o token de login para desconectar da conta."""
    if os.path.exists(TOKEN_FILE):
        os.remove(TOKEN_FILE)
        return True
    return False
