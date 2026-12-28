import os
import hashlib
import secrets
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS
from db import (
    init_db, get_user, create_user, approve_user, block_user,
    get_pending_users, get_all_users, add_balance, deduct_balance,
    get_agent, get_all_agents, add_working_balance, deduct_working_balance,
    add_transaction, get_transaction, get_user_transactions,
    get_all_transactions, get_pending_transactions,
    approve_transaction, reject_transaction,
    add_message, get_open_messages, reply_message,
    audit, get_audit_logs, get_setting, set_setting, get_stats
)

app = Flask(__name__)
CORS(app)

OWNER_IDS = [8697347468]
ADMIN_IDS = [8841940780, 6830760645]

def is_owner(tg_id):
    return int(tg_id) in OWNER_IDS

def is_admin(tg_id):
    return int(tg_id) in OWNER_IDS + ADMIN_IDS

def hash_pwd(pwd):
    return hashlib.sha256(pwd.encode()).hexdigest()

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "time": datetime.now().isoformat()})

# ============= AUTH =============
@app.route('/api/login', methods=['POST'])
def api_login():
    d = request.json
    tg_id = int(d.get("tg_id", 0))
    if is_owner(tg_id):
        return jsonify({"role": "owner", "tg_id": tg_id})
    if is_admin(tg_id):
        return jsonify({"role": "admin", "tg_id": tg_id})
    u = get_user(tg_id)
    if not u:
        return jsonify({"error": "user not found"}), 404
    if u["blocked"]:
        return jsonify({"error": "blocked"}), 403
    return jsonify({"role": "user", "tg_id": tg_id, "status": u["status"]})

@app.route('/api/register', methods=['POST'])
def api_register():
    d = request.json
    u = create_user(d["tg_id"], d.get("username",""), d.get("first_name",""))
    return jsonify({"tg_id": u["tg_id"], "user_id": u["user_id"], "status": u["status"]})

# ============= USER ENDPOINTS =============
@app.route('/api/user/<int:tg_id>', methods=['GET'])
def api_get_user(tg_id):
    u = get_user(tg_id)
    if not u:
        return jsonify({"error": "not found"}), 404
    return jsonify({
        "tg_id": u["tg_id"], "username": u["username"], "first_name": u["first_name"],
        "user_id": u["user_id"], "phone": u["phone"], "balance": u["balance"],
        "total_deposits": u["total_deposits"], "total_withdrawals": u["total_withdrawals"],
        "status": u["status"], "blocked": u["blocked"]
    })

@app.route('/api/user/<int:tg_id>/transactions', methods=['GET'])
def api_user_tx(tg_id):
    txs = get_user_transactions(tg_id)
    return jsonify([{
        "id": t["id"], "ref": t["ref"], "type": t["type"], "amount": t["amount"],
        "method": t["method"], "agent": t["agent_username"], "status": t["status"],
        "created_at": t["created_at"]
    } for t in txs])

# ============= DEPOSIT =============
@app.route('/api/deposit', methods=['POST'])
def api_deposit():
    d = request.json
    tg_id = int(d["tg_id"])
    amount = float(d["amount"])
    method = d.get("method", "Telebirr")
    agent_tg_id = int(d.get("agent_tg_id", 0))
    agent_username = d.get("agent_username", "")
    u = get_user(tg_id)
    if not u:
        return jsonify({"error": "user not found"}), 404
    if u["blocked"]:
        return jsonify({"error": "blocked"}), 403
    if amount < float(get_setting("min_deposit", "10")):
        return jsonify({"error": "min_deposit"}), 400
    tid, ref = add_transaction(tg_id, "deposit", amount, method, agent_tg_id, agent_username)
    audit(tg_id, "user", "deposit_request", ref, f"{amount} ETB via {method}")
    return jsonify({"transaction_id": tid, "ref": ref, "status": "pending"})

@app.route('/api/withdraw', methods=['POST'])
def api_withdraw():
    d = request.json
    tg_id = int(d["tg_id"])
    amount = float(d["amount"])
    method = d.get("method", "Telebirr")
    phone = d.get("phone", "")
    u = get_user(tg_id)
    if not u:
        return jsonify({"error": "user not found"}), 404
    if u["blocked"]:
        return jsonify({"error": "blocked"}), 403
    if amount < float(get_setting("min_withdraw", "350")):
        return jsonify({"error": "min_withdraw"}), 400
    if amount > u["balance"]:
        return jsonify({"error": "insufficient_balance"}), 400
    deduct_balance(tg_id, amount)
    tid, ref = add_transaction(tg_id, "withdraw", amount, method, 0, "", phone)
    audit(tg_id, "user", "withdraw_request", ref, f"{amount} ETB via {method}")
    return jsonify({"transaction_id": tid, "ref": ref, "status": "pending", "new_balance": u["balance"] - amount})

# ============= ADMIN ENDPOINTS =============
@app.route('/api/admin/<int:tg_id>/dashboard', methods=['GET'])
def api_admin_dashboard(tg_id):
    if not is_admin(tg_id):
        return jsonify({"error": "unauthorized"}), 403
    a = get_agent(tg_id)
    if not a:
        return jsonify({"error": "agent not found"}), 404
    txs = get_pending_transactions()
    return jsonify({
        "agent": {
            "tg_id": a["tg_id"], "username": a["username"], "name": a["name"],
            "working_balance": a["working_balance"],
            "total_approved_deposits": a["total_approved_deposits"],
            "total_approved_withdrawals": a["total_approved_withdrawals"],
            "commission_earned": a["commission_earned"]
        },
        "pending_transactions": [{
            "id": t["id"], "ref": t["ref"], "type": t["type"], "amount": t["amount"],
            "method": t["method"], "user_tg_id": t["user_tg_id"], "status": t["status"]
        } for t in txs]
    })

@app.route('/api/admin/approve', methods=['POST'])
def api_admin_approve():
    d = request.json
    agent_tg_id = int(d["agent_tg_id"])
    tid = int(d["transaction_id"])
    if not is_admin(agent_tg_id):
        return jsonify({"error": "unauthorized"}), 403
    rate = float(get_setting("commission_rate", "10"))
    result = approve_transaction(tid, agent_tg_id, rate)
    if result is None:
        return jsonify({"error": "transaction not found or already processed"}), 404
    if isinstance(result, dict) and result.get("error") == "insufficient_working_balance":
        return jsonify({"error": "insufficient_working_balance"}), 400
    audit(agent_tg_id, "admin", "approve_transaction", tid, f"rate={rate}%")
    return jsonify({"ok": True, "transaction": result})

@app.route('/api/admin/reject', methods=['POST'])
def api_admin_reject():
    d = request.json
    agent_tg_id = int(d["agent_tg_id"])
    tid = int(d["transaction_id"])
    if not is_admin(agent_tg_id):
        return jsonify({"error": "unauthorized"}), 403
    result = reject_transaction(tid)
    if not result:
        return jsonify({"error": "transaction not found"}), 404
    audit(agent_tg_id, "admin", "reject_transaction", tid)
    return jsonify({"ok": True})

# ============= OWNER ENDPOINTS =============
@app.route('/api/owner/<int:tg_id>/dashboard', methods=['GET'])
def api_owner_dashboard(tg_id):
    if not is_owner(tg_id):
        return jsonify({"error": "unauthorized"}), 403
    stats = get_stats()
    agents = get_all_agents()
    return jsonify({
        "stats": stats,
        "agents": [{
            "tg_id": a["tg_id"], "username": a["username"], "name": a["name"],
            "role": a["role"], "working_balance": a["working_balance"],
            "total_approved_deposits": a["total_approved_deposits"],
            "commission_earned": a["commission_earned"]
        } for a in agents]
    })

@app.route('/api/owner/allocate', methods=['POST'])
def api_owner_allocate():
    d = request.json
    owner_tg_id = int(d["owner_tg_id"])
    if not is_owner(owner_tg_id):
        return jsonify({"error": "unauthorized"}), 403
    agent_tg_id = int(d["agent_tg_id"])
    amount = float(d["amount"])
    note = d.get("note", "")
    add_working_balance(agent_tg_id, amount, owner_tg_id, note)
    audit(owner_tg_id, "owner", "allocate_funds", agent_tg_id, f"{amount} ETB")
    return jsonify({"ok": True})

@app.route('/api/owner/setcommission', methods=['POST'])
def api_owner_setcommission():
    d = request.json
    owner_tg_id = int(d["owner_tg_id"])
    if not is_owner(owner_tg_id):
        return jsonify({"error": "unauthorized"}), 403
    rate = float(d["rate"])
    set_setting("commission_rate", rate)
    audit(owner_tg_id, "owner", "set_commission", "", f"{rate}%")
    return jsonify({"ok": True, "commission_rate": rate})

@app.route('/api/owner/users', methods=['GET'])
def api_owner_users():
    users = get_all_users()
    return jsonify([{
        "tg_id": u["tg_id"], "username": u["username"], "first_name": u["first_name"],
        "user_id": u["user_id"], "balance": u["balance"], "status": u["status"],
        "blocked": u["blocked"]
    } for u in users])

@app.route('/api/owner/block', methods=['POST'])
def api_owner_block():
    d = request.json
    owner_tg_id = int(d["owner_tg_id"])
    if not is_owner(owner_tg_id):
        return jsonify({"error": "unauthorized"}), 403
    block_user(int(d["user_tg_id"]), int(d.get("blocked", 1)))
    audit(owner_tg_id, "owner", "block_user", d["user_tg_id"])
    return jsonify({"ok": True})

@app.route('/api/owner/audit', methods=['GET'])
def api_owner_audit():
    logs = get_audit_logs(100)
    return jsonify([{
        "id": l["id"], "actor": l["actor_tg_id"], "role": l["actor_role"],
        "action": l["action"], "target": l["target_id"], "details": l["details"],
        "created_at": l["created_at"]
    } for l in logs])

# ============= SUPPORT =============
@app.route('/api/support/send', methods=['POST'])
def api_support_send():
    d = request.json
    mid = add_message(int(d["user_tg_id"]), d["message"])
    return jsonify({"message_id": mid})

@app.route('/api/support/list', methods=['GET'])
def api_support_list():
    msgs = get_open_messages()
    return jsonify([{
        "id": m["id"], "user_tg_id": m["user_tg_id"], "message": m["message"],
        "status": m["status"], "created_at": m["created_at"]
    } for m in msgs])

@app.route('/api/support/reply', methods=['POST'])
def api_support_reply():
    d = request.json
    reply_message(int(d["message_id"]), d["reply"])
    return jsonify({"ok": True})

# ============= START =============
if __name__ == '__main__':
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
