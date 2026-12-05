DROP TABLE IF EXISTS devices;

CREATE TABLE devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip TEXT UNIQUE NOT NULL,
    mac TEXT,
    custom_name TEXT,
    device_type TEXT,
    status TEXT,
    last_seen TIMESTAMP
);