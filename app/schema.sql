CREATE TABLE schema_version(version INTEGER NOT NULL);
INSERT INTO schema_version VALUES(1);
CREATE TABLE users(
 id INTEGER PRIMARY KEY, student_no TEXT NOT NULL UNIQUE,
 password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('student','admin')),
 session_version INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE equipment(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL,
 description TEXT NOT NULL DEFAULT '', total_quantity INTEGER NOT NULL CHECK(total_quantity>=0),
 checked_out_quantity INTEGER NOT NULL DEFAULT 0,
 is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
 CHECK(checked_out_quantity BETWEEN 0 AND total_quantity)
);
CREATE TABLE slot_inventory(
 id INTEGER PRIMARY KEY, equipment_id INTEGER NOT NULL REFERENCES equipment(id),
 business_date TEXT NOT NULL, slot_code TEXT NOT NULL CHECK(slot_code IN ('S1','S2','S3')),
 start_at TEXT NOT NULL, end_at TEXT NOT NULL,
 capacity INTEGER NOT NULL CHECK(capacity>=0), reserved_quantity INTEGER NOT NULL DEFAULT 0,
 is_open INTEGER NOT NULL DEFAULT 1 CHECK(is_open IN (0,1)),
 UNIQUE(equipment_id,business_date,slot_code), CHECK(reserved_quantity BETWEEN 0 AND capacity)
);
CREATE TABLE reservations(
 id INTEGER PRIMARY KEY, reservation_no TEXT NOT NULL UNIQUE,
 user_id INTEGER NOT NULL REFERENCES users(id), slot_id INTEGER NOT NULL REFERENCES slot_inventory(id),
 quantity INTEGER NOT NULL CHECK(quantity IN (1,2)),
 status TEXT NOT NULL CHECK(status IN ('confirmed','cancelled','checked_out','returned','no_show')),
 created_at TEXT NOT NULL, checked_out_at TEXT, returned_at TEXT, cancelled_at TEXT
);
CREATE UNIQUE INDEX uq_active_reservation ON reservations(user_id,slot_id)
 WHERE status IN ('confirmed','checked_out');
CREATE INDEX idx_reservations_user ON reservations(user_id,created_at DESC,id DESC);
CREATE INDEX idx_reservations_slot ON reservations(slot_id,status);
CREATE INDEX idx_slots_end ON slot_inventory(end_at);
CREATE TABLE idempotency_requests(
 user_id INTEGER NOT NULL REFERENCES users(id), key TEXT NOT NULL, request_hash TEXT NOT NULL,
 reservation_id INTEGER NOT NULL REFERENCES reservations(id), created_at TEXT NOT NULL,
 UNIQUE(user_id,key)
);
CREATE TABLE audit_events(
 id INTEGER PRIMARY KEY, actor_user_id INTEGER REFERENCES users(id), action TEXT NOT NULL,
 entity_type TEXT NOT NULL, entity_id INTEGER NOT NULL, before_json TEXT,
 after_json TEXT NOT NULL, occurred_at TEXT NOT NULL, request_id TEXT NOT NULL
);
