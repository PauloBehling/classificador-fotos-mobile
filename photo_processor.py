import os
from datetime import datetime
from exif import Image
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import database

# Inicializador do Geocoder Nominatim (OpenStreetMap - gratuito)
geolocator = Nominatim(user_agent="gcp_photo_classifier_mobile_app")

def decimal_degrees(deg, min, sec, ref):
    """Converte coordenadas GPS do formato Graus/Minutos/Segundos para Decimal."""
    decimal = deg + (min / 60.0) + (sec / 3600.0)
    if ref in ['S', 'W']:
        decimal = -decimal
    return decimal

def obter_metadados_foto(caminho_foto):
    """
    Lê uma imagem local e extrai a Data/Hora original, Latitude e Longitude.
    Retorna um dicionário com os dados processados ou None se falhar.
    """
    if not os.path.exists(caminho_foto):
        return None
        
    try:
        with open(caminho_foto, 'rb') as img_file:
            img = Image(img_file)
            
        metadados = {
            "data_hora": None,
            "latitude": None,
            "longitude": None,
            "turno": None
        }
        
        # 1. Extrair Data e Hora
        if img.has_exif and hasattr(img, 'datetime_original'):
            # Formato EXIF padrão: "AAAA:MM:DD HH:MM:SS"
            dt_str = img.datetime_original
            try:
                dt_obj = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
                metadados["data_hora"] = dt_obj
                metadados["turno"] = obter_turno_por_horario(dt_obj.hour)
            except ValueError:
                pass
        
        # Se não tiver data no EXIF, usa a data de modificação do arquivo
        if not metadados["data_hora"]:
            mtime = os.path.getmtime(caminho_foto)
            dt_obj = datetime.fromtimestamp(mtime)
            metadados["data_hora"] = dt_obj
            metadados["turno"] = obter_turno_por_horario(dt_obj.hour)

        # 2. Extrair Coordenadas GPS
        if img.has_exif and hasattr(img, 'gps_latitude') and hasattr(img, 'gps_longitude'):
            lat_deg = img.gps_latitude
            lat_ref = img.gps_latitude_ref
            lng_deg = img.gps_longitude
            lng_ref = img.gps_longitude_ref
            
            # Converter coordenadas para decimais
            metadados["latitude"] = decimal_degrees(lat_deg[0], lat_deg[1], lat_deg[2], lat_ref)
            metadados["longitude"] = decimal_degrees(lng_deg[0], lng_deg[1], lng_deg[2], lng_ref)
            
        return metadados
    except Exception as e:
        print(f"Erro ao processar EXIF da foto {caminho_foto}: {e}")
        return None

def obter_turno_por_horario(hora):
    """Retorna o turno (MANHA, TARDE ou NOITE) baseado na hora inteira."""
    if 6 <= hora < 12:
        return "MANHA"
    elif 12 <= hora < 18:
        return "TARDE"
    else:
        return "NOITE"

def obter_endereco_por_gps(latitude, longitude):
    """
    Faz geocodificação reversa usando a API gratuita Nominatim.
    Retorna uma string com o endereço legível.
    """
    if latitude is None or longitude is None:
        return "Coordenadas não disponíveis"
        
    try:
        # Timeout curto para não travar a UI caso esteja sem internet
        location = geolocator.reverse((latitude, longitude), timeout=5)
        if location:
            return location.address
        return f"Coordenadas: {latitude:.6f}, {longitude:.6f}"
    except Exception as e:
        print(f"Erro de geocodificação reversa: {e}")
        return f"Lat: {latitude:.6f}, Lng: {longitude:.6f} (Sem conexão)"

def detectar_cliente_por_gps(latitude, longitude, margem_metros=150):
    """
    Verifica se as coordenadas fornecidas correspondem a algum cliente
    cadastrado dentro do raio de margem especificado (em metros).
    Retorna o dicionário do Cliente ou None se não encontrar correspondência.
    """
    if latitude is None or longitude is None:
        return None
        
    clientes = database.cliente_listar()
    
    ponto_foto = (latitude, longitude)
    cliente_mais_proximo = None
    menor_distancia = margem_metros + 1
    
    for clie in clientes:
        if clie['latitude'] is not None and clie['longitude'] is not None:
            ponto_cliente = (clie['latitude'], clie['longitude'])
            distancia = geodesic(ponto_foto, ponto_cliente).meters
            
            if distancia <= margem_metros and distancia < menor_distancia:
                menor_distancia = distancia
                cliente_mais_proximo = clie
                
    return cliente_mais_proximo

if __name__ == "__main__":
    # Teste rápido de turnos
    print("Teste de turnos:")
    for h in [7, 12, 19, 3]:
        print(f"Hora {h:02d}:00 -> Turno: {obter_turno_por_horario(h)}")
