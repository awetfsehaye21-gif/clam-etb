import sqlite3
from datetime import datetime
import secrets

DB = "clam_etb.db"

def conn():
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def now():
    return datetime.now().isoformat()

def init_db():
    c = conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        tg_id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        phone TEXT,
        user_id TEXT UNIQUE,
        password_hash TEXT,
        balance REAL DEFAULT 0,
        total_deposits REAL DEFAULT 0,
        total_withdrawals REAL DEFAULT 0,
        status TEXT DEFAULT 'pending',
        created_at TEXT,
        blocked INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS agents(
        tg_id INTEGER PRIMARY KEY,
        username TEXT UNIQUE,
        name TEXT,
        role TEXT DEFAULT 'admin',
        working_balance REAL DEFAULT 0,
        total_approved_deposits REAL DEFAULT 0,
        total_approved_withdrawals REAL DEFAULT 0,
        commission_earned REAL DEFAULT 0,
        status TEXT DEFAULT 'active',
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS transactions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ref TEXT UNIQUE,
        user_tg_id INTEGER,
        type TEXT,
        amount REAL,
        method TEXT,
        agent_tg_id INTEGER,
        agent_username TEXT,
        phone TEXT,
        status TEXT DEFAULT 'pending',
        note TEXT,
        created_at TEXT,
        processed_at TEXT
    );

    CREATE TABLE IF NOT EXISTS commissions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_tg_id INTEGER,
        transaction_id INTEGER,
        amount REAL,
        rate REAL,
        type TEXT,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS working_funds(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_tg_id INTEGER,
        amount REAL,
        type TEXT,
        note TEXT,
        owner_tg_id INTEGER,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS fund_requests(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_tg_id INTEGER,
        amount REAL,
        note TEXT,
        status TEXT DEFAULT 'pending',
        created_at TEXT,
        processed_at TEXT
    );

    CREATE TABLE IF NOT EXISTS messages(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_tg_id INTEGER,
        from_role TEXT,
        message TEXT,
        reply TEXT,
        status TEXT DEFAULT 'open',
        created_at TEXT,
        replied_at TEXT
    );

    CREATE TABLE IF NOT EXISTS audit_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        actor_tg_id INTEGER,
        actor_role TEXT,
        action TEXT,
        target_id TEXT,
        details TEXT,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS sessions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER,
        token TEXT UNIQUE,
        role TEXT,
        expires_at TEXT,
        created_at TEXT
    );

    CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY,
        value TEXT
    );
    """)

    # Default settings
    c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('commission_rate','10')")
    c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('min_deposit','10')")
    c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('min_withdraw','350')")

    # Default agents: 1 Owner + 2 Admin (Aaron will be added later)
    agents = [
        (8697347468, 'awetfsehaye1', 'awetfsehaye1', 'owner'),
        (8841940780, 'Enblabet', 'Enblabet', 'admin'),
        (6830760645, 'Awetfsehaye', 'Awetfsehaye', 'admin'),
    ]
    for a in agents:
        c.execute(
            "INSERT OR IGNORE INTO agents(tg_id, username, name, role, status, created_at) VALUES(?,?,?,?,?,?)",
            (a[0], a[1], a[2], a[3], 'active', now())
        )
    c.commit()
    c.close()

def gen_ref():
    return "TX" + secrets.token_hex(4).upper()

def get_user(tg_id):
    c = conn()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    c.close()
    return r

def get_user_by_id(user_id):
    c = conn()
    r = c.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
    c.close()
    return r

def create_user(tg_id, username, first_name):
    c = conn()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    if r:
        c.close()
        return r
    user_id = "CL" + str(tg_id)[-6:]
    c.execute(
        "INSERT INTO users(tg_id, username, first_name, user_id, created_at) VALUES(?,?,?,?,?)",
        (tg_id, username or "", first_name or "", user_id, now())
    )
    c.commit()
    r = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    c.close()
    return r

def set_user_password(tg_id, pwd_hash):
    c = conn()
    c.execute("UPDATE users SET password_hash=? WHERE tg_id=?", (pwd_hash, tg_id))
    c.commit()
    c.close()

def approve_user(tg_id):
    c = conn()
    c.execute("UPDATE users SET status='active' WHERE tg_id=?", (tg_id,))
    c.commit()
    c.close()

def block_user(tg_id, blocked=1):
    c = conn()
    c.execute("UPDATE users SET blocked=? WHERE tg_id=?", (blocked, tg_id))
    c.commit()
    c.close()

def get_pending_users():
    c = conn()
    r = c.execute("SELECT * FROM users WHERE status='pending' ORDER BY created_at DESC").fetchall()
    c.close()
    return r

def get_all_users():
    c = conn()
    r = c.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    c.close()
    return r

def add_balance(tg_id, amount):
    c = conn()
    c.execute("UPDATE users SET balance = balance + ? WHERE tg_id=?", (amount, tg_id))
    c.commit()
    c.close()

def deduct_balance(tg_id, amount):
    c = conn()
    c.execute("UPDATE users SET balance = balance - ? WHERE tg_id=?", (amount, tg_id))
    c.commit()
    c.close()

def add_deposit_total(tg_id, amount):
    c = conn()
    c.execute("UPDATE users SET total_deposits = total_deposits + ? WHERE tg_id=?", (amount, tg_id))
    c.commit()
    c.close()

def add_withdraw_total(tg_id, amount):
    c = conn()
    c.execute("UPDATE users SET total_withdrawals = total_withdrawals + ? WHERE tg_id=?", (amount, tg_id))
    c.commit()
    c.close()

def get_agent(tg_id):
    c = conn()
    r = c.execute("SELECT * FROM agents WHERE tg_id=?", (tg_id,)).fetchone()
    c.close()
    return r

def get_all_agents():
    c = conn()
    r = c.execute("SELECT * FROM agents ORDER BY role, tg_id").fetchall()
    c.close()
    return r

def add_working_balance(agent_tg_id, amount, owner_tg_id, note=""):
    c = conn()
    c.execute("UPDATE agents SET working_balance = working_balance + ? WHERE tg_id=?", (amount, agent_tg_id))
    c.execute(
        "INSERT INTO working_funds(agent_tg_id, amount, type, note, owner_tg_id, created_at) VALUES(?,?,?,?,?,?)",
        (agent_tg_id, amount, "allocation", note, owner_tg_id, now())
    )
    c.commit()
    c.close()

def deduct_working_balance(agent_tg_id, amount):
    c = conn()
    c.execute("UPDATE agents SET working_balance = working_balance - ? WHERE tg_id=?", (amount, agent_tg_id))
    c.commit()
    c.close()

def add_commission(agent_tg_id, tx_id, amount, rate, type_):
    c = conn()
    c.execute(
        "INSERT INTO commissions(agent_tg_id, transaction_id, amount, rate, type, created_at) VALUES(?,?,?,?,?,?)",
        (agent_tg_id, tx_id, amount, rate, type_, now())
    )
    c.execute("UPDATE agents SET commission_earned = commission_earned + ? WHERE tg_id=?", (amount, agent_tg_id))
    c.commit()
    c.close()

def add_transaction(user_tg_id, type_, amount, method="", agent_tg_id=0, agent_username="", phone=""):
    c = conn()
    ref = gen_ref()
    c.execute(
        "INSERT INTO transactions(ref, user_tg_id, type, amount, method, agent_tg_id, agent_username, phone, status, created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (ref, user_tg_id, type_, amount, method, agent_tg_id, agent_username, phone, 'pending', now())
    )
    tid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    c.close()
    return tid, ref

def get_transaction(tid):
    c = conn()
    r = c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    c.close()
    return r

def get_user_transactions(tg_id, limit=50):
    c = conn()
    r = c.execute("SELECT * FROM transactions WHERE user_tg_id=? ORDER BY id DESC LIMIT ?", (tg_id, limit)).fetchall()
    c.close()
    return r

def get_all_transactions(limit=100):
    c = conn()
    r = c.execute("SELECT * FROM transactions ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    c.close()
    return r

def get_pending_transactions():
    c = conn()
    r = c.execute("SELECT * FROM transactions WHERE status='pending' ORDER BY id DESC").fetchall()
    c.close()
    return r

def approve_transaction(tid, agent_tg_id, commission_rate=10):
    c = conn()
    t = c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    if not t or t["status"] != "pending":
        c.close()
        return None
    if t["type"] == "deposit":
        agent = c.execute("SELECT * FROM agents WHERE tg_id=?", (agent_tg_id,)).fetchone()
        if not agent or agent["working_balance"] < t["amount"]:
            c.close()
            return {"error": "insufficient_working_balance"}
        c.execute("UPDATE agents SET working_balance = working_balance - ? WHERE tg_id=?", (t["amount"], agent_tg_id))
        c.execute("UPDATE agents SET total_approved_deposits = total_approved_deposits + ? WHERE tg_id=?", (t["amount"], agent_tg_id))
        c.execute("UPDATE users SET balance = balance + ? WHERE tg_id=?", (t["amount"], t["user_tg_id"]))
        c.execute("UPDATE users SET total_deposits = total_deposits + ? WHERE tg_id=?", (t["amount"], t["user_tg_id"]))
        commission = t["amount"] * (commission_rate / 100.0)
        c.execute("INSERT INTO commissions(agent_tg_id, transaction_id, amount, rate, type, created_at) VALUES(?,?,?,?,?,?)",
                  (agent_tg_id, tid, commission, commission_rate, "deposit", now()))
        c.execute("UPDATE agents SET commission_earned = commission_earned + ? WHERE tg_id=?", (commission, agent_tg_id))
    elif t["type"] == "withdraw":
        c.execute("UPDATE agents SET total_approved_withdrawals = total_approved_withdrawals + ? WHERE tg_id=?", (t["amount"], agent_tg_id))
        c.execute("UPDATE users SET total_withdrawals = total_withdrawals + ? WHERE tg_id=?", (t["amount"], t["user_tg_id"]))
        commission = t["amount"] * (commission_rate / 100.0)
        c.execute("INSERT INTO commissions(agent_tg_id, transaction_id, amount, rate, type, created_at) VALUES(?,?,?,?,?,?)",
                  (agent_tg_id, tid, commission, commission_rate, "withdraw", now()))
        c.execute("UPDATE agents SET commission_earned = commission_earned + ? WHERE tg_id=?", (commission, agent_tg_id))
    c.execute("UPDATE transactions SET status='approved', processed_at=? WHERE id=?", (now(), tid))
    c.commit()
    c.close()
    return dict(t)

def reject_transaction(tid):
    c = conn()
    t = c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
    if not t or t["status"] != "pending":
        c.close()
        return None
    c.execute("UPDATE transactions SET status='rejected', processed_at=? WHERE id=?", (now(), tid))
    c.commit()
    c.close()
    return dict(t)

def add_message(user_tg_id, message):
    c = conn()
    c.execute("INSERT INTO messages(user_tg_id, from_role, message, created_at) VALUES(?,?,?,?)",
              (user_tg_id, 'user', message, now()))
    mid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit()
    c.close()
    return mid

def get_open_messages():
    c = conn()
    r = c.execute("SELECT * FROM messages WHERE status='open' ORDER BY id DESC").fetchall()
    c.close()
    return r

def reply_message(mid, reply_text):
    c = conn()
    c.execute("UPDATE messages SET reply=?, status='closed', replied_at=? WHERE id=?", (reply_text, now(), mid))
    c.commit()
    c.close()

def audit(actor_tg_id, role, action, target="", details=""):
    c = conn()
    c.execute("INSERT INTO audit_logs(actor_tg_id, actor_role, action, target_id, details, created_at) VALUES(?,?,?,?,?,?)",
              (actor_tg_id, role, action, str(target), details, now()))
    c.commit()
    c.close()

def get_audit_logs(limit=100):
    c = conn()
    r = c.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    c.close()
    return r

def get_setting(key, default=""):
    c = conn()
    r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    c.close()
    return r["value"] if r else default

def set_setting(key, value):
    c = conn()
    c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, str(value)))
    c.commit()
    c.close()

def get_stats():
    c = conn()
    total = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    active = c.execute("SELECT COUNT(*) FROM users WHERE status='active'").fetchone()[0]
    blocked = c.execute("SELECT COUNT(*) FROM users WHERE blocked=1").fetchone()[0]
    pending_users = c.execute("SELECT COUNT(*) FROM users WHERE status='pending'").fetchone()[0]
    balance = c.execute("SELECT COALESCE(SUM(balance),0) FROM users").fetchone()[0]
    deposits = c.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='deposit' AND status='approved'").fetchone()[0]
    withdrawals = c.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE type='withdraw' AND status='approved'").fetchone()[0]
    pending_tx = c.execute("SELECT COUNT(*) FROM transactions WHERE status='pending'").fetchone()[0]
    working = c.execute("SELECT COALESCE(SUM(working_balance),0) FROM agents").fetchone()[0]
    commissions = c.execute("SELECT COALESCE(SUM(amount),0) FROM commissions").fetchone()[0]
    c.close()
    return {
        "total": total, "active": active, "blocked": blocked,
        "pending_users": pending_users, "balance": balance,
        "deposits": deposits, "withdrawals": withdrawals,
        "pending_tx": pending_tx, "working": working,
        "commissions": commissions
    }
