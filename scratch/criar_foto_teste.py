import os
from exif import Image

def criar_imagem_com_gps(caminho_saida, lat, lng, data_hora_str):
    # Criar uma imagem JPEG de 1x1 pixel em branco
    # 1x1 JPEG minimal bytes
    bytes_minimal_jpg = b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00`\x00`\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.\' \",#\x1c\x1c(7),01444\x1f\'9=82<.342\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\xff\xda\x00\x0c\x01\x01\x00\x00\x3f\x00\xb2\xc0\x07\xff\xd9'
    
    # Escrever os bytes iniciais em um arquivo temporário
    with open(caminho_saida, 'wb') as f:
        f.write(bytes_minimal_jpg)
        
    # Recarregar usando a biblioteca exif
    with open(caminho_saida, 'rb') as f:
        img = Image(f)
        
    # Converter coordenadas lat/lng em formato EXIF Graus/Minutos/Segundos
    def dec_to_dms(deg):
        abs_deg = abs(deg)
        d = int(abs_deg)
        md = (abs_deg - d) * 60
        m = int(md)
        s = round((md - m) * 60, 4)
        return (float(d), float(m), float(s))
        
    lat_dms = dec_to_dms(lat)
    lng_dms = dec_to_dms(lng)
    
    img.gps_latitude = lat_dms
    img.gps_latitude_ref = 'N' if lat >= 0 else 'S'
    img.gps_longitude = lng_dms
    img.gps_longitude_ref = 'E' if lng >= 0 else 'W'
    
    # Formato EXIF data_hora: "YYYY:MM:DD HH:MM:SS"
    img.datetime_original = data_hora_str
    
    # Escrever de volta
    with open(caminho_saida, 'wb') as f:
        f.write(img.get_file())
        
    print(f"Foto criada com sucesso: {caminho_saida}")
    print(f"  Lat: {lat} ({img.gps_latitude_ref} {lat_dms})")
    print(f"  Lng: {lng} ({img.gps_longitude_ref} {lng_dms})")
    print(f"  Data/Hora: {data_hora_str}")

if __name__ == '__main__':
    os.makedirs('teste-fotos', exist_ok=True)
    # Foto 1: São Paulo, Praça da Sé (Cliente 1 cadastrado perto)
    criar_imagem_com_gps('teste-fotos/foto_praca_da_se.jpg', -23.550520, -46.633308, '2026:05:21 10:15:30')
    
    # Foto 2: Outra localização, e.g. Campinas (Novo Local)
    criar_imagem_com_gps('teste-fotos/foto_campinas.jpg', -22.9099, -47.0626, '2026:05:21 15:45:00')
