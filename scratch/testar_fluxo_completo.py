import os
import shutil
import database
import photo_processor

def testar():
    print("=== INICIANDO TESTE DE FLUXO E INTEGRAÇÃO ===")
    
    # 1. Inicializar banco de dados
    if os.path.exists(database.DB_NAME):
        os.remove(database.DB_NAME)
    database.db_init()
    print("1. Banco de dados reinicializado com sucesso.")
    
    # 2. Cadastrar Cliente 1
    cli_id = database.cliente_adicionar(
        nome="Cliente Praça da Sé",
        endereco="Praça da Sé, São Paulo, SP",
        latitude=-23.550520,
        longitude=-46.633308
    )
    print(f"2. Cliente cadastrado: ID {cli_id} - 'Cliente Praça da Sé'")
    
    # 3. Listar clientes cadastrados
    clientes = database.cliente_listar()
    print(f"   Total de clientes no banco: {len(clientes)}")
    
    # 4. Agendar uma visita pendente para hoje
    vis_id = database.visita_adicionar(
        cliente_id=cli_id,
        data_hora_inicio="2026-05-21 10:00",
        turno="MANHA",
        status="PENDENTE"
    )
    print(f"3. Visita agendada: ID {vis_id} - Turno MANHA, Status PENDENTE")
    
    # 5. Analisar as duas fotos geradas
    fotos_dir = 'teste-fotos'
    fotos = [os.path.join(fotos_dir, f) for f in os.listdir(fotos_dir) if f.endswith('.jpg')]
    print(f"4. Analisando {len(fotos)} fotos...")
    
    fotos_analisadas = []
    for f in fotos:
        print(f"\n   -> Lendo metadados de: {f}")
        meta = photo_processor.obter_metadados_foto(f)
        if meta:
            meta["caminho_local"] = f
            meta["nome_arquivo"] = os.path.basename(f)
            
            # Geolocalizar
            if meta["latitude"] and meta["longitude"]:
                cliente_sugerido = photo_processor.detectar_cliente_por_gps(meta["latitude"], meta["longitude"])
                meta["cliente_sugerido"] = cliente_sugerido
                
                if cliente_sugerido:
                    meta["endereco"] = cliente_sugerido["endereco"]
                    print(f"      [GEO MATCH] Cliente sugerido encontrado: {cliente_sugerido['nome']}")
                else:
                    meta["endereco"] = photo_processor.obter_endereco_por_gps(meta["latitude"], meta["longitude"])
                    print(f"      [NOVO LOCAL] Endereço obtido via Nominatim: {meta['endereco']}")
            else:
                meta["cliente_sugerido"] = None
                meta["endereco"] = "Sem coordenadas GPS"
            
            print(f"      Turno: {meta['turno']}")
            print(f"      Data/Hora EXIF: {meta['data_hora']}")
            fotos_analisadas.append(meta)
            
    # 6. Organizar localmente na pasta 'Organizado'
    print("\n5. Simulando a organização local ('Confirmar e Organizar')...")
    organizado_base = os.path.join(fotos_dir, "Organizado")
    if os.path.exists(organizado_base):
        shutil.rmtree(organizado_base)
        
    for foto in fotos_analisadas:
        cliente = foto["cliente_sugerido"]
        cliente_nome = cliente["nome"] if cliente else "Novo_Cliente_Nao_Identificado"
        pasta_turno = f"{foto['data_hora'].strftime('%Y-%m-%d')}_{foto['turno']}"
        
        destino_dir = os.path.join(organizado_base, cliente_nome, pasta_turno)
        os.makedirs(destino_dir, exist_ok=True)
        shutil.copy(foto["caminho_local"], os.path.join(destino_dir, foto["nome_arquivo"]))
        print(f"   Copiado: {foto['nome_arquivo']} -> {destino_dir}")
        
        # Marcar visita associada como concluída
        if cliente:
            hoje = foto["data_hora"].strftime("%Y-%m-%d")
            visitas = database.visita_listar()
            for vis in visitas:
                if vis["cliente_id"] == cliente["id"] and vis["status"] == "PENDENTE" and vis["data_hora_inicio"].startswith(hoje):
                    database.visita_atualizar_status(vis["id"], "CONCLUIDA", "pasta_simulada_drive_id")
                    print(f"   [AGENDA UPDATE] Visita ID {vis['id']} marcada como CONCLUIDA!")
                    
    # Verificar status atualizado da visita
    visitas_finais = database.visita_listar()
    print(f"\n6. Histórico de Visitas final:")
    for v in visitas_finais:
        print(f"   Cliente: {v['cliente_nome']} | Agenda: {v['data_hora_inicio']} | Turno: {v['turno']} | Status: {v['status']}")
        
    print("\n=== TESTE FINALIZADO COM SUCESSO ===")

if __name__ == '__main__':
    testar()
