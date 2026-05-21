import flet as ft

# Wrapper para compatibilidade do flet.colors na versão moderna do Flet
class ColorsWrapper:
    def __getattr__(self, name):
        if name == "grey":
            class GreyDict:
                def __getitem__(self, key):
                    if key == 900: return ft.Colors.GREY_900
                    if key == 850: return ft.Colors.GREY_800
                    if key == 950: return ft.Colors.GREY_900
                    return "grey" + str(key)
            return GreyDict()
        upper_name = name.upper()
        if hasattr(ft.Colors, upper_name):
            return getattr(ft.Colors, upper_name)
        return getattr(ft.Colors, name, None)

ft.colors = ColorsWrapper()
ft.icons = ft.Icons  # Compatibilidade Flet 0.85+: icons agora em ft.Icons

import os
import shutil
import asyncio
from datetime import datetime
import database
import photo_processor
import drive_service

async def main(page: ft.Page):
    # Inicializar banco de dados
    database.db_init()
    
    # Configurações de página para uma experiência premium
    page.title = "Classificador de Fotos & Visitas"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 20
    try:
        page.window.width = 450
        page.window.height = 800
    except Exception:
        pass  # window API varia por versao/plataforma
    page.theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=ft.colors.INDIGO_400,
            secondary=ft.colors.TEAL_400,
            surface=ft.colors.grey[900],
            error=ft.colors.RED_accent
        )
    )

    # Estado global do aplicativo
    current_tab = 0
    analysed_photos = []  # Lista de fotos lidas da pasta
    google_drive_connected = False
    drive_service_client = None
    
    async def verificar_conexao_drive():
        nonlocal google_drive_connected, drive_service_client
        try:
            google_drive_connected = await asyncio.to_thread(drive_service.esta_conectado)
            if google_drive_connected:
                drive_service_client = await asyncio.to_thread(drive_service.obter_servico_drive)
        except Exception as ex:
            print(f"Erro na conexao em background com Drive: {ex}")

    # --- ELEMENTOS COMPARTILHADOS & POPUPS ---
    
    def show_snackbar(text, is_error=False):
        page.snack_bar = ft.SnackBar(
            content=ft.Text(text, color=ft.colors.WHITE),
            bgcolor=ft.colors.RED_800 if is_error else ft.colors.GREEN_800,
            duration=4000
        )
        page.snack_bar.open = True
        page.update()

    # --- TELA 1: DASHBOARD & CLASSIFICADOR ---
    
    selected_directory_text = ft.Text("Nenhuma pasta selecionada", color=ft.colors.GREY_500, size=12)
    photos_list_container = ft.Column(scroll=ft.ScrollMode.ADAPTIVE, spacing=15, expand=True)
    
    # Card de resumo das fotos
    summary_card = ft.Container(
        content=ft.Text("Selecione uma pasta para carregar as fotos.", color=ft.colors.GREY_400),
        bgcolor=ft.colors.GREY_900,
        padding=15,
        border_radius=10,
        visible=True
    )

    # FilePicker para selecionar diretório de fotos
    directory_picker = ft.FilePicker()
    page.services.append(directory_picker)

    async def escolher_pasta(e):
        nonlocal analysed_photos
        try:
            path = await directory_picker.get_directory_path()
            if not path:
                show_snackbar("Seleção cancelada", is_error=True)
                return
                
            selected_directory_text.value = path
            photos_list_container.controls.clear()
            analysed_photos.clear()
            
            # Carregar fotos locais (.jpg, .jpeg, .png)
            valid_extensions = ('.jpg', '.jpeg', '.png')
            try:
                files = [os.path.join(path, f) for f in os.listdir(path) if f.lower().endswith(valid_extensions)]
            except Exception as ex:
                show_snackbar(f"Erro ao acessar diretório: {str(ex)}", is_error=True)
                return
                
            if not files:
                show_snackbar("Nenhuma foto encontrada na pasta selecionada.", is_error=True)
                summary_card.content = ft.Text("Nenhuma imagem compatível encontrada (.jpg, .png).", color=ft.colors.RED_400)
                page.update()
                return
                
            summary_card.content = ft.Row([
                ft.Icon(ft.icons.PHOTO_LIBRARY, color=ft.colors.TEAL),
                ft.Text(f"{len(files)} fotos encontradas. Analisando dados GPS...", size=14, weight=ft.FontWeight.BOLD)
            ])
            page.update()
            
            # Processar metadados de cada foto
            for idx, file_path in enumerate(files):
                # Ler EXIF em uma thread em background
                metadata = await asyncio.to_thread(photo_processor.obter_metadados_foto, file_path)
                if metadata:
                    metadata["caminho_local"] = file_path
                    metadata["nome_arquivo"] = os.path.basename(file_path)
                    
                    # Tentar associar a um cliente geograficamente (margem 150m)
                    if metadata["latitude"] and metadata["longitude"]:
                        cliente_sugerido = await asyncio.to_thread(
                            photo_processor.detectar_cliente_por_gps, 
                            metadata["latitude"], 
                            metadata["longitude"]
                        )
                        metadata["cliente_sugerido"] = cliente_sugerido
                        if cliente_sugerido:
                            metadata["endereco"] = cliente_sugerido["endereco"]
                        else:
                            # Chamar geocodificação reversa em background apenas se for novo local
                            metadata["endereco"] = await asyncio.to_thread(
                                photo_processor.obter_endereco_por_gps, 
                                metadata["latitude"], 
                                metadata["longitude"]
                            )
                    else:
                        metadata["cliente_sugerido"] = None
                        metadata["endereco"] = "Sem coordenadas GPS"
                        
                    analysed_photos.append(metadata)
                    
                    # Criar card visual para a foto analisada
                    cliente_nome = metadata["cliente_sugerido"]["nome"] if metadata["cliente_sugerido"] else "Novo Local / Não Identificado"
                    turno_badge = ft.Container(
                        content=ft.Text(metadata["turno"], size=10, weight=ft.FontWeight.BOLD, color=ft.colors.BLACK),
                        bgcolor=ft.colors.YELLOW_600 if metadata["turno"] == "MANHA" else (ft.colors.ORANGE_500 if metadata["turno"] == "TARDE" else ft.colors.BLUE_700),
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                        border_radius=5
                    )
                    
                    photo_card = ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Image(src=file_path, width=80, height=80, fit=ft.BoxFit.COVER, border_radius=8),
                                ft.Column([
                                    ft.Text(metadata["nome_arquivo"], size=14, weight=ft.FontWeight.BOLD, overflow=ft.TextOverflow.ELLIPSIS, max_lines=1),
                                    ft.Text(f"GPS: {cliente_nome}", size=12, color=ft.colors.TEAL_300 if metadata["cliente_sugerido"] else ft.colors.ORANGE_300),
                                    ft.Text(metadata["endereco"], size=10, color=ft.colors.GREY_400, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS, width=220),
                                ], expand=True)
                            ], alignment=ft.MainAxisAlignment.START),
                            ft.Row([
                                ft.Text(metadata["data_hora"].strftime("%d/%m/%Y %H:%M"), size=11, color=ft.colors.GREY_500),
                                ft.VerticalDivider(),
                                turno_badge
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                        ]),
                        bgcolor=ft.colors.grey[900],
                        padding=12,
                        border_radius=10,
                        border=ft.Border.all(1, ft.colors.TEAL_400 if metadata["cliente_sugerido"] else ft.colors.GREY_800)
                    )
                    photos_list_container.controls.append(photo_card)
                    page.update()
                    
            summary_card.content = ft.Row([
                ft.Icon(ft.icons.CHECK_CIRCLE, color=ft.colors.GREEN),
                ft.Text(f"Análise concluída: {len(analysed_photos)} fotos prontas para organização.", size=14, color=ft.colors.GREEN_400)
            ])
            page.update()
            
        except Exception as ex:
            show_snackbar(f"Erro ao ler pasta: {str(ex)}", is_error=True)

    async def executar_classificacao(e):
        nonlocal drive_service_client, google_drive_connected
        if not analysed_photos:
            show_snackbar("Nenhuma foto analisada para classificar.", is_error=True)
            return
            
        # Verificar conexão Drive
        if not google_drive_connected or not drive_service_client:
            # Fallback local simulado se não configurado
            show_snackbar("Drive não conectado. As fotos serão copiadas localmente na pasta 'Organizado'.")
            for foto in analysed_photos:
                cliente = foto["cliente_sugerido"]
                cliente_nome = cliente["nome"] if cliente else "Novo_Cliente_Nao_Identificado"
                pasta_turno = f"{foto['data_hora'].strftime('%Y-%m-%d')}_{foto['turno']}"
                
                # Criar caminho local simulado em background
                destino_dir = os.path.join(selected_directory_text.value, "Organizado", cliente_nome, pasta_turno)
                await asyncio.to_thread(os.makedirs, destino_dir, exist_ok=True)
                await asyncio.to_thread(shutil.copy, foto["caminho_local"], os.path.join(destino_dir, foto["nome_arquivo"]))
            
            show_snackbar("Fotos organizadas localmente com sucesso!")
            photos_list_container.controls.clear()
            analysed_photos.clear()
            summary_card.content = ft.Text("Fotos organizadas localmente. Selecione outra pasta.", color=ft.colors.GREEN_400)
            page.update()
            return
            
        # FLUXO DRIVE REAL
        try:
            progress_ring = ft.ProgressRing(width=20, height=20, stroke_width=2)
            summary_card.content = ft.Row([progress_ring, ft.Text("Criando estruturas e fazendo upload das fotos no Drive...")])
            page.update()
            
            for foto in analysed_photos:
                cliente = foto["cliente_sugerido"]
                if not cliente:
                    # Se não detectado geograficamente, associar ao primeiro cliente cadastrado ou genérico
                    clientes = await asyncio.to_thread(database.cliente_listar)
                    if clientes:
                        cliente = clientes[0]
                    else:
                        # Criar cliente padrão se banco vazio
                        clie_id = await asyncio.to_thread(
                            database.cliente_adicionar,
                            "Cliente Genérico", 
                            "Padrão de Geolocalização", 
                            foto["latitude"], 
                            foto["longitude"]
                        )
                        cliente = await asyncio.to_thread(database.cliente_buscar_por_id, clie_id)
                
                # Garantir pasta do cliente no Drive
                if not cliente["pasta_destino_id"]:
                    pasta_cli_id = await asyncio.to_thread(drive_service.criar_pasta, drive_service_client, cliente["nome"])
                    await asyncio.to_thread(database.cliente_atualizar_pasta, cliente["id"], pasta_cli_id)
                    cliente["pasta_destino_id"] = pasta_cli_id
                    
                # Garantir subpasta de visita AAAA-MM-DD_TURNO
                pasta_turno_nome = f"{foto['data_hora'].strftime('%Y-%m-%d')}_{foto['turno']}"
                
                # Para evitar duplicar pastas de visitas no mesmo dia/turno, criamos a pasta e fazemos o upload
                pasta_visita_id = await asyncio.to_thread(
                    drive_service.criar_pasta, 
                    drive_service_client, 
                    pasta_turno_nome, 
                    parent_id=cliente["pasta_destino_id"]
                )
                
                # Fazer upload da foto
                await asyncio.to_thread(
                    drive_service.upload_arquivo, 
                    drive_service_client, 
                    foto["caminho_local"], 
                    foto["nome_arquivo"], 
                    pasta_visita_id
                )
                
                # Se houver visitas pendentes para esse cliente no mesmo dia, marcar como CONCLUIDA
                visitas = await asyncio.to_thread(database.visita_listar)
                hoje = foto["data_hora"].strftime("%Y-%m-%d")
                for vis in visitas:
                    if vis["cliente_id"] == cliente["id"] and vis["status"] == "PENDENTE" and vis["data_hora_inicio"].startswith(hoje):
                        await asyncio.to_thread(database.visita_atualizar_status, vis["id"], "CONCLUIDA", pasta_visita_id)
            
            show_snackbar("Fotos organizadas e enviadas para o Google Drive!")
            photos_list_container.controls.clear()
            analysed_photos.clear()
            summary_card.content = ft.Text("Sucesso! Fotos classificadas no Drive. Selecione outra pasta.", color=ft.colors.GREEN_400)
            page.update()
            
        except Exception as ex:
            show_snackbar(f"Erro no processamento do Drive: {str(ex)}", is_error=True)
            summary_card.content = ft.Text("Falha na classificação.", color=ft.colors.RED_400)
            page.update()

    dashboard_view = ft.Container(
        content=ft.Column([
            ft.Text("Classificador de Visitas", size=24, weight=ft.FontWeight.BOLD, color=ft.colors.INDIGO_300),
            ft.Text("Selecione uma pasta com fotos de campo tiradas pelo celular para classificar.", size=12, color=ft.colors.GREY_400),
            ft.Divider(),
            ft.Row([
                ft.ElevatedButton("Escolher Pasta de Fotos", icon=ft.icons.FOLDER_OPEN, on_click=escolher_pasta),
                selected_directory_text
            ], wrap=True),
            summary_card,
            photos_list_container,
            ft.ElevatedButton(
                "Confirmar e Organizar",
                icon=ft.icons.PLAY_ARROW_ROUNDED,
                bgcolor=ft.colors.INDIGO,
                color=ft.colors.WHITE,
                width=float("inf"),
                on_click=executar_classificacao,
                height=50
            )
        ], spacing=15, expand=True),
        expand=True
    )

    # --- TELA 2: CADASTRO DE CLIENTES ---
    
    txt_cli_nome = ft.TextField(label="Nome do Cliente", border_color=ft.colors.INDIGO_300)
    txt_cli_endereco = ft.TextField(label="Endereço (ou auto-preencher via GPS)", border_color=ft.colors.INDIGO_300)
    txt_cli_lat = ft.TextField(label="Latitude", border_color=ft.colors.INDIGO_200, read_only=True, width=150)
    txt_cli_lng = ft.TextField(label="Longitude", border_color=ft.colors.INDIGO_200, read_only=True, width=150)
    clientes_list = ft.Column(scroll=ft.ScrollMode.ADAPTIVE, expand=True)

    async def obter_gps_atual(e):
        try:
            # Usar API de geolocalização nativa do Flet (Android/Desktop)
            gps_data = page.geolocation.get_current_position(timeout=10000)
            if gps_data:
                txt_cli_lat.value = str(gps_data.latitude)
                txt_cli_lng.value = str(gps_data.longitude)
                
                # Obter endereço reversamente
                txt_cli_endereco.value = await asyncio.to_thread(photo_processor.obter_endereco_por_gps, gps_data.latitude, gps_data.longitude)
                page.update()
                show_snackbar("Coordenadas GPS obtidas com sucesso!")
            else:
                show_snackbar("Não foi possível acessar o GPS. Verifique as permissões.", is_error=True)
        except Exception as ex:
            # GPS físico indisponível no ambiente de desktop, usamos coordenadas simuladas
            show_snackbar("GPS físico indisponível no dispositivo. Usando coordenadas simuladas (Praça da Sé, SP).")
            txt_cli_lat.value = "-23.550520"
            txt_cli_lng.value = "-46.633308"
            txt_cli_endereco.value = await asyncio.to_thread(photo_processor.obter_endereco_por_gps, -23.550520, -46.633308)
            page.update()

    def salvar_cliente(e):
        if not txt_cli_nome.value:
            show_snackbar("Preencha o nome do cliente.", is_error=True)
            return
            
        lat = float(txt_cli_lat.value) if txt_cli_lat.value else None
        lng = float(txt_cli_lng.value) if txt_cli_lng.value else None
        
        database.cliente_adicionar(
            nome=txt_cli_nome.value,
            endereco=txt_cli_endereco.value,
            latitude=lat,
            longitude=lng
        )
        
        # Limpar campos
        txt_cli_nome.value = ""
        txt_cli_endereco.value = ""
        txt_cli_lat.value = ""
        txt_cli_lng.value = ""
        
        atualizar_lista_clientes()
        show_snackbar("Cliente cadastrado com sucesso!")
        page.update()

    def atualizar_lista_clientes():
        clientes_list.controls.clear()
        clientes = database.cliente_listar()
        
        for c in clientes:
            gps_info = f"GPS: {c['latitude']:.4f}, {c['longitude']:.4f}" if c['latitude'] else "Sem coordenadas GPS"
            
            card = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.icons.BUSINESS, color=ft.colors.INDIGO_300),
                        ft.Text(c['nome'], size=16, weight=ft.FontWeight.BOLD),
                    ], alignment=ft.MainAxisAlignment.START),
                    ft.Text(c['endereco'] or "Nenhum endereço cadastrado", size=12, color=ft.colors.GREY_400),
                    ft.Row([
                        ft.Text(gps_info, size=10, color=ft.colors.GREY_500),
                        ft.IconButton(
                            icon=ft.icons.DELETE, 
                            icon_color=ft.colors.RED_400,
                            on_click=lambda _, cid=c['id']: deletar_cliente(cid)
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                ]),
                bgcolor=ft.colors.grey[900],
                padding=12,
                border_radius=10,
                border=ft.Border.all(1, ft.colors.grey[850])
            )
            clientes_list.controls.append(card)
        page.update()

    def deletar_cliente(cid):
        database.cliente_excluir(cid)
        atualizar_lista_clientes()
        show_snackbar("Cliente removido.")

    clientes_view = ft.Container(
        content=ft.Column([
            ft.Text("Cadastro de Clientes", size=24, weight=ft.FontWeight.BOLD, color=ft.colors.INDIGO_300),
            ft.Text("Cadastre os locais visitados para permitir a classificação geográfica automática.", size=12, color=ft.colors.GREY_400),
            ft.Divider(),
            txt_cli_nome,
            txt_cli_endereco,
            ft.Row([
                txt_cli_lat,
                txt_cli_lng,
                ft.IconButton(icon=ft.icons.MY_LOCATION, icon_color=ft.colors.TEAL, on_click=obter_gps_atual, tooltip="Capturar GPS Atual")
            ]),
            ft.ElevatedButton("Salvar Cliente", icon=ft.icons.SAVE, on_click=salvar_cliente, bgcolor=ft.colors.INDIGO, color=ft.colors.WHITE),
            ft.Divider(),
            ft.Text("Clientes Cadastrados", size=16, weight=ft.FontWeight.BOLD),
            clientes_list
        ], spacing=10, expand=True),
        expand=True
    )

    # --- TELA 3: AGENDA DE VISITAS ---
    
    dropdown_clientes = ft.Dropdown(label="Selecione o Cliente", border_color=ft.colors.INDIGO_300)
    txt_vis_data = ft.TextField(label="Data/Hora Planejada (AAAA-MM-DD HH:MM)", value=datetime.now().strftime("%Y-%m-%d %H:%M"), border_color=ft.colors.INDIGO_300)
    dropdown_turnos = ft.Dropdown(
        label="Turno da Visita",
        border_color=ft.colors.INDIGO_300,
        options=[
            ft.dropdown.Option("MANHA"),
            ft.dropdown.Option("TARDE"),
            ft.dropdown.Option("NOITE")
        ],
        value="MANHA"
    )
    visitas_list = ft.Column(scroll=ft.ScrollMode.ADAPTIVE, expand=True)

    def salvar_visita(e):
        if not dropdown_clientes.value:
            show_snackbar("Selecione um cliente.", is_error=True)
            return
            
        database.visita_adicionar(
            cliente_id=int(dropdown_clientes.value),
            data_hora_inicio=txt_vis_data.value,
            turno=dropdown_turnos.value,
            status="PENDENTE"
        )
        
        atualizar_lista_visitas()
        show_snackbar("Visita agendada com sucesso!")
        page.update()

    def atualizar_lista_visitas():
        visitas_list.controls.clear()
        
        # Recarregar dropdown de clientes
        clientes = database.cliente_listar()
        dropdown_clientes.options = [ft.dropdown.Option(str(c['id']), c['nome']) for c in clientes]
        
        visitas = database.visita_listar()
        for v in visitas:
            status_color = ft.colors.GREEN_accent if v['status'] == "CONCLUIDA" else ft.colors.AMBER_400
            
            card = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Column([
                            ft.Text(v['cliente_nome'], size=16, weight=ft.FontWeight.BOLD),
                            ft.Text(f"Agenda: {v['data_hora_inicio']} - {v['turno']}", size=12, color=ft.colors.GREY_400)
                        ]),
                        ft.Container(
                            content=ft.Text(v['status'], size=10, weight=ft.FontWeight.BOLD, color=ft.colors.BLACK),
                            bgcolor=status_color,
                            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                            border_radius=5
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Row([
                        ft.Text(v['cliente_endereco'] or "Sem endereço", size=10, color=ft.colors.GREY_500, width=250, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.IconButton(
                            icon=ft.icons.DELETE, 
                            icon_color=ft.colors.RED_400,
                            on_click=lambda _, vid=v['id']: deletar_visita(vid)
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                ]),
                bgcolor=ft.colors.grey[900],
                padding=12,
                border_radius=10,
                border=ft.Border.all(1, ft.colors.grey[850])
            )
            visitas_list.controls.append(card)
        page.update()

    def deletar_visita(vid):
        database.visita_excluir(vid)
        atualizar_lista_visitas()
        show_snackbar("Visita excluída.")

    visitas_view = ft.Container(
        content=ft.Column([
            ft.Text("Agenda de Visitas", size=24, weight=ft.FontWeight.BOLD, color=ft.colors.INDIGO_300),
            ft.Text("Gerencie e agende novos atendimentos de campo.", size=12, color=ft.colors.GREY_400),
            ft.Divider(),
            dropdown_clientes,
            ft.Row([
                txt_vis_data,
                dropdown_turnos
            ]),
            ft.ElevatedButton("Agendar Visita", icon=ft.icons.EVENT, on_click=salvar_visita, bgcolor=ft.colors.INDIGO, color=ft.colors.WHITE),
            ft.Divider(),
            ft.Text("Histórico e Próximas Visitas", size=16, weight=ft.FontWeight.BOLD),
            visitas_list
        ], spacing=10, expand=True),
        expand=True
    )

    # --- ELEMENTO INICIALIZADOR DE CONTEÚDO ---
    
    content_area = ft.Container(content=dashboard_view, expand=True)

    def on_nav_change(e):
        nonlocal current_tab
        current_tab = e.control.selected_index
        if current_tab == 0:
            content_area.content = dashboard_view
        elif current_tab == 1:
            content_area.content = clientes_view
            atualizar_lista_clientes()
        elif current_tab == 2:
            content_area.content = visitas_view
            atualizar_lista_visitas()
        page.update()

    page.navigation_bar = ft.NavigationBar(
        destinations=[
            ft.NavigationBarDestination(icon=ft.icons.PHOTO_LIBRARY_ROUNDED, label="Classificar"),
            ft.NavigationBarDestination(icon=ft.icons.PEOPLE_ROUNDED, label="Clientes"),
            ft.NavigationBarDestination(icon=ft.icons.CALENDAR_MONTH_ROUNDED, label="Agenda"),
        ],
        selected_index=0,
        on_change=on_nav_change,
        bgcolor=ft.colors.grey[950]
    )

    # Inicializar as telas com dados do banco
    atualizar_lista_clientes()
    atualizar_lista_visitas()

    # Adicionar o container ao topo
    page.add(content_area)
    
    # Iniciar verificação de conexão com Google Drive em background
    await verificar_conexao_drive()

# Rodar o app
if __name__ == "__main__":
    ft.app(target=main)
