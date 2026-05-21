import sqlite3
import os

DB_NAME = "database.db"

def get_connection():
    """Retorna uma conexão ativa com o banco de dados SQLite."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # Permite acessar colunas pelo nome (ex: row['nome'])
    return conn

def db_init():
    """Inicializa as tabelas do banco de dados se não existirem."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Criar tabela de Clientes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS clientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL,
        endereco TEXT,
        latitude REAL,
        longitude REAL,
        pasta_destino_id TEXT
    )
    """)
    
    # Criar tabela de Visitas
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visitas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cliente_id INTEGER NOT NULL,
        data_hora_inicio TEXT NOT NULL,
        turno TEXT NOT NULL,  -- MANHA, TARDE, NOITE
        status TEXT NOT NULL DEFAULT 'PENDENTE', -- PENDENTE, CONCLUIDA
        pasta_visita_criada TEXT,
        FOREIGN KEY (cliente_id) REFERENCES clientes (id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()
    conn.close()

# --- CRUD CLIENTES ---

def cliente_adicionar(nome, endereco=None, latitude=None, longitude=None, pasta_destino_id=None):
    """Adiciona um novo cliente ao banco."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO clientes (nome, endereco, latitude, longitude, pasta_destino_id)
    VALUES (?, ?, ?, ?, ?)
    """, (nome, endereco, latitude, longitude, pasta_destino_id))
    cliente_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return cliente_id

def cliente_listar():
    """Retorna a lista de todos os clientes."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clientes ORDER BY nome ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def cliente_buscar_por_id(cliente_id):
    """Busca um cliente específico pelo ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def cliente_atualizar_pasta(cliente_id, pasta_destino_id):
    """Atualiza o ID da pasta do Google Drive/OneDrive associada ao cliente."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE clientes SET pasta_destino_id = ? WHERE id = ?
    """, (pasta_destino_id, cliente_id))
    conn.commit()
    conn.close()

def cliente_excluir(cliente_id):
    """Exclui um cliente e suas visitas associadas (on delete cascade)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
    conn.commit()
    conn.close()

# --- CRUD VISITAS ---

def visita_adicionar(cliente_id, data_hora_inicio, turno, status="PENDENTE", pasta_visita_criada=None):
    """Agenda/adiciona uma nova visita."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO visitas (cliente_id, data_hora_inicio, turno, status, pasta_visita_criada)
    VALUES (?, ?, ?, ?, ?)
    """, (cliente_id, data_hora_inicio, turno, status, pasta_visita_criada))
    visita_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return visita_id

def visita_listar():
    """Retorna todas as visitas com informações do cliente correspondente."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT v.*, c.nome AS cliente_nome, c.endereco AS cliente_endereco
    FROM visitas v
    JOIN clientes c ON v.cliente_id = c.id
    ORDER BY v.data_hora_inicio DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def visita_atualizar_status(visita_id, status, pasta_visita_criada=None):
    """Atualiza o status da visita (ex: de PENDENTE para CONCLUIDA) e o ID da pasta da visita criada."""
    conn = get_connection()
    cursor = conn.cursor()
    if pasta_visita_criada:
        cursor.execute("""
        UPDATE visitas SET status = ?, pasta_visita_criada = ? WHERE id = ?
        """, (status, pasta_visita_criada, visita_id))
    else:
        cursor.execute("""
        UPDATE visitas SET status = ? WHERE id = ?
        """, (status, visita_id))
    conn.commit()
    conn.close()

def visita_excluir(visita_id):
    """Exclui uma visita."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM visitas WHERE id = ?", (visita_id,))
    conn.commit()
    conn.close()

# Inicialização automática ao rodar o script diretamente
if __name__ == "__main__":
    db_init()
    print("Banco de dados SQLite inicializado com sucesso!")
