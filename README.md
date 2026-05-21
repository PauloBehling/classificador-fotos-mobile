# Classificador de Fotos & Visitas Mobile (Android)

Este aplicativo foi desenvolvido em **Flet (Python + Flutter)** para permitir que engenheiros, técnicos ou inspetores de campo classifiquem fotos de visitas automaticamente com base em geolocalização (GPS) e turnos. Ele integra um **Cadastro de Clientes** e uma **Agenda de Visitas**, além de se integrar de forma segura com o **Google Drive** para arquivar e organizar tudo de forma estruturada.

---

## 🚀 Funcionalidades principais

1. **Classificação Inteligente**:
   - Lê as fotos de uma pasta local do celular ou computador.
   - Extrai metadados GPS (EXIF) e data/hora originais de cada foto.
   - Determina automaticamente o **Turno** (MANHA, TARDE, NOITE).
   - Utiliza Geocodificação Reversa (OpenStreetMap Nominatim) para descobrir o endereço da foto.
   - Associa as fotos ao cliente correspondente geograficamente (raio de 150m).
2. **Organização no Drive (ou Local)**:
   - Cria uma pasta para cada Cliente no Drive.
   - Cria subpastas de visitas no padrão: `AAAA-MM-DD_<TURNO>` (ex: `2026-05-21_MANHA`).
   - Faz o upload de todas as fotos organizadas.
   - *Possui fallback local automatizado para trabalhar offline ou sem chaves API configuradas.*
3. **Cadastro de Clientes**:
   - Permite cadastrar nome e endereço.
   - **GPS Nativo**: Botão para capturar as coordenadas de latitude/longitude atuais usando o chip de GPS do próprio celular de campo.
4. **Agenda de Visitas**:
   - Agendamento básico por data, hora e turno.
   - Baixa e marca automaticamente as visitas agendadas como `CONCLUIDA` quando as fotos daquele dia são classificadas.

---

## 🛠️ Como Executar Localmente

### 1. Ativar o Ambiente Virtual
No terminal PowerShell, navegue até a pasta do projeto e execute:
```powershell
.venv\Scripts\Activate.ps1
```

### 2. Executar o Aplicativo
Com o ambiente virtual ativado, rode o comando:
```bash
python main.py
```
*O aplicativo abrirá em uma janela desktop idêntica à tela do celular.*

---

## 📂 Integração com o Google Drive (Opcional)

Por padrão, se você não configurar as chaves do Google, o app funcionará perfeitamente em **Modo Local**, copiando as fotos e criando a estrutura de pastas organizada dentro do próprio diretório selecionado.

Para ativar o envio direto para o seu Google Drive pessoal ou corporativo, siga os passos abaixo:

1. Acesse o [Google Cloud Console](https://console.cloud.google.com/).
2. Crie um novo projeto.
3. Vá em **APIs e Serviços > Biblioteca** e ative a **Google Drive API**.
4. Vá em **Tela de Consentimento OAuth**, configure como *Externo* ou *Interno* (se for Workspace) e adicione seu e-mail de teste.
5. Vá em **Credenciais**, clique em **Criar Credenciais > ID do cliente OAuth**.
   - Tipo de aplicativo: **App de Computador** (Desktop App).
6. Faça o download do arquivo JSON gerado, renomeie-o exatamente para `credentials.json` e coloque-o na raiz deste projeto.
7. Ao rodar o app e clicar em classificar, uma tela de navegador será aberta uma única vez para você autorizar o login seguro na sua conta Google. O token de login fica salvo localmente de forma criptografada em `token.pickle`.

---

## 📱 Como Disponibilizar Direto para o Usuário (APK)

Como combinamos o envio direto do arquivo APK para o usuário (via WhatsApp, E-mail ou Drive), o processo para gerar o instalador é extremamente simples usando o próprio Flet.

### Requisitos no computador que compilará o app:
*   [Flutter SDK](https://docs.flutter.dev/get-started/install) instalado e configurado no PATH do Windows.

### Comando para Gerar o APK:
Com o ambiente ativado e as dependências instaladas, rode o comando na raiz do projeto:
```bash
flet build apk
```

Este comando:
1. Compila todo o código Python do app.
2. Cria o empacotamento oficial do Flutter para Android.
3. Gera um arquivo APK otimizado e assinado em:
   `build/apk/app-release.apk` (ou nome equivalente gerado pelo Flet).

### Instalação no Celular do Usuário:
1. Envie o arquivo `.apk` gerado para o celular do usuário final.
2. O usuário deve tocar no arquivo para iniciar a instalação.
3. Se o Android exibir o aviso de segurança do sistema, o usuário deve ir em configurações e habilitar **"Permitir desta fonte"** (já que o aplicativo foi compilado diretamente por você e não está publicado na loja Google Play).
4. O app será instalado e estará pronto para uso em campo!
