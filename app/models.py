import sqlite3
from flask import current_app, g

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    with current_app.open_resource('schema.sql') as f:
        db.executescript(f.read().decode('utf8'))

def save_scan_results(results):
    db = get_db()
    for host in results:
        existing = db.execute(
            'SELECT id FROM devices WHERE ip = ?', (host['ip'],)
        ).fetchone()
        
        if existing:
            db.execute(
                'UPDATE devices SET mac = ?, status = ?, last_seen = CURRENT_TIMESTAMP WHERE ip = ?',
                (host['mac'], host['status'], host['ip'])
            )
        else:
            db.execute(
                'INSERT INTO devices (ip, mac, status, custom_name, device_type, first_seen) VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)',
                (host['ip'], host['mac'], host['status'], '', host.get('type', 'Inconnu'))
            )
    db.commit()

def get_all_devices(search_query=None):
    db = get_db()
    if search_query:
        query = """
            SELECT * FROM devices 
            WHERE ip LIKE ? OR custom_name LIKE ? OR mac LIKE ? OR device_type LIKE ?
            ORDER BY ip
        """
        param = f"%{search_query}%"
        return db.execute(query, (param, param, param, param)).fetchall()
    else:
        return db.execute('SELECT * FROM devices ORDER BY ip').fetchall()

def get_device(device_id):
    db = get_db()
    return db.execute('SELECT * FROM devices WHERE id = ?', (device_id,)).fetchone()

def update_device(device_id, custom_name, device_type):
    db = get_db()
    db.execute(
        'UPDATE devices SET custom_name = ?, device_type = ? WHERE id = ?',
        (custom_name, device_type, device_id)
    )
    db.commit()

def delete_device(device_id):
    db = get_db()
    db.execute('DELETE FROM devices WHERE id = ?', (device_id,))
    db.commit()

def get_dashboard_stats():
    db = get_db()
    total = db.execute('SELECT COUNT(*) FROM devices').fetchone()[0]
    online = db.execute("SELECT COUNT(*) FROM devices WHERE status = 'online'").fetchone()[0]
    offline = total - online
    
    last_scan_row = db.execute('SELECT MAX(last_seen) FROM devices').fetchone()
    last_scan = last_scan_row[0] if last_scan_row and last_scan_row[0] else "Jamais"
    
    return {
        'total': total,
        'online': online,
        'offline': offline,
        'last_scan': last_scan
    }