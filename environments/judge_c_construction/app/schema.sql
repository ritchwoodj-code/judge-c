-- Judge-C document-control schema. Every statement is idempotent.

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    name TEXT,
    number TEXT,
    owner TEXT,
    architect TEXT,
    contractor TEXT
);

CREATE TABLE IF NOT EXISTS sheets (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    sheet_no TEXT,
    title TEXT,
    discipline TEXT,
    revision TEXT,
    issued_date TEXT
);

CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    room_no TEXT,
    name TEXT,
    level TEXT,
    area_sqft REAL,
    ceiling_type TEXT
);

CREATE TABLE IF NOT EXISTS room_renumbering (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    addendum_id INTEGER,
    old_room_no TEXT,
    new_room_no TEXT
);

CREATE TABLE IF NOT EXISTS equipment_schedule (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    tag TEXT,
    equip_type TEXT,
    room_no TEXT,
    model TEXT,
    qty INTEGER,
    gpm REAL,
    head_ft REAL,
    hp REAL,
    unit_price REAL,
    access_panel_required INTEGER
);

CREATE TABLE IF NOT EXISTS door_schedule (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    door_no TEXT,
    room_no TEXT,
    fire_rating_min INTEGER,
    hardware_set TEXT,
    width_in REAL,
    height_in REAL
);

CREATE TABLE IF NOT EXISTS hardware_sets (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    set_no TEXT,
    item_code TEXT,
    description TEXT,
    qty INTEGER
);

CREATE TABLE IF NOT EXISTS fa_devices (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    device_tag TEXT,
    device_type TEXT,
    room_no TEXT,
    candela INTEGER,
    mounting TEXT,
    mounting_height_in REAL
);

CREATE TABLE IF NOT EXISTS spec_reqs (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    section TEXT,
    item TEXT,
    param TEXT,
    value TEXT,
    unit TEXT,
    review_days INTEGER
);

CREATE TABLE IF NOT EXISTS submittal_log (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    number TEXT,
    spec_section TEXT,
    title TEXT,
    submitted_date TEXT,
    review_days INTEGER,
    due_date TEXT,
    status TEXT,
    from_party TEXT
);

CREATE TABLE IF NOT EXISTS submittal_items (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    submittal_id INTEGER,
    line_no INTEGER,
    item TEXT,
    param TEXT,
    value TEXT,
    unit TEXT,
    qty INTEGER
);

CREATE TABLE IF NOT EXISTS rfis (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    number TEXT,
    subject TEXT,
    question TEXT,
    status TEXT,
    opened_date TEXT,
    closed_date TEXT,
    cites_json TEXT,
    created_by TEXT
);

-- A NULL scope means the addendum applies everywhere. A scope such as 'sheets: A-104, A-109' limits it to those.
CREATE TABLE IF NOT EXISTS addenda (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    number TEXT,
    issued_date TEXT,
    section TEXT,
    item TEXT,
    param TEXT,
    value TEXT,
    unit TEXT,
    answers_rfi TEXT,
    text TEXT,
    scope TEXT
);

CREATE TABLE IF NOT EXISTS change_orders (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    number TEXT,
    line_no INTEGER,
    item TEXT,
    qty REAL,
    unit TEXT,
    unit_price REAL,
    extended REAL
);

CREATE TABLE IF NOT EXISTS closeout_reqs (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    spec_section TEXT,
    doc_type TEXT,
    equipment_tag TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS closeout_received (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    spec_section TEXT,
    doc_type TEXT,
    equipment_tag TEXT,
    received_date TEXT
);

-- The submittal register: one row per submittal revision. API-only, so sql_query refuses it.
CREATE TABLE IF NOT EXISTS submittal_revisions (
    id INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL,
    submittal_id INTEGER,
    revision INTEGER,
    state TEXT,
    supersedes_id INTEGER,
    issued_date TEXT
);

-- App tables written by the API. The grader reads these.

CREATE TABLE IF NOT EXISTS submittal_actions (
    id INTEGER PRIMARY KEY,
    submittal_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    cites_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rfi_closures (
    id INTEGER PRIMARY KEY,
    rfi_id INTEGER NOT NULL,
    answer TEXT,
    cites_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    to_party TEXT,
    subject TEXT,
    body TEXT,
    cites_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);

INSERT OR IGNORE INTO meta (key, value) VALUES ('version', '0');
