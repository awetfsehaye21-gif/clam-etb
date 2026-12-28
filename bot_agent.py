import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from db import (
    init_db, get_user, get_user_by_id, get_agent, get_all_agents,
    get_pending_users, get_all_users, get_stats, get_all_transactions,
    get_pending_transactions, approve_transaction, reject_transaction,
    add_working_balance, get_open_messages, reply_message,
    get_setting, set_setting, audit, get_audit_logs, approve_user
)

BOT_TOKEN = "9115681739:AAG5kFNXsKMm359C1d0-bb3chhvQG_QhZKM"
OWNER_ID = 8697347468
OWNER_URL = "https://awetfsehaye21-gif.github.io/clam-etb/owner.html"
ADMIN_URL = "https://awetfsehaye21-gif.github.io/clam-etb/admin.html"

def is_owner(tg_id):
    return tg_id == OWNER_ID

def is_agent(tg_id):
    a = get_agent(tg_id)
    return a and a["status"] == "active"

# ============= START =============
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if is_owner(u.id):
        await owner_panel(update, ctx)
        return
    if is_agent(u.id):
        await admin_panel(update, ctx)
        return
    await update.message.reply_text("🚫 ይህ ቦት ለAgent ብቻ ነው።")

async def owner_panel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    s = get_stats()
    text = (
        f"👑 <b>CLAM ETB - Owner Panel</b>\n\n"
        f"👥 Users: {s['total']} (✅ {s['active']} | 🚫 {s['blocked']})\n"
        f"⏳ Pending users: {s['pending_users']}\n"
        f"💰 Total Balance: {s['balance']:.2f} ETB\n"
        f"📥 Deposits: {s['deposits']:.2f} ETB\n"
        f"📤 Withdrawals: {s['withdrawals']:.2f} ETB\n"
        f"💼 Working Funds: {s['working']:.2f} ETB\n"
        f"💵 Commissions: {s['commissions']:.2f} ETB\n"
        f"⏳ Pending Tx: {s['pending_tx']}"
    )
    kb = [
        [InlineKeyboardButton("📱 Owner Dashboard", web_app=WebAppInfo(url=OWNER_URL))],
        [InlineKeyboardButton("👥 Users", callback_data="users"),
         InlineKeyboardButton("⏳ Pending Users", callback_data="pending_users")],
        [InlineKeyboardButton("💼 Agents", callback_data="agents"),
         InlineKeyboardButton("📊 Stats", callback_data="stats")],
        [InlineKeyboardButton("📜 Audit Logs", callback_data="audit"),
         InlineKeyboardButton("💬 Support", callback_data="support_list")],
    ]
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))

async def admin_panel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    a = get_agent(update.effective_user.id)
    pending = get_pending_transactions()
    text = (
        f"👨‍💼 <b>CLAM ETB - Agent Panel</b>\n\n"
        f"👤 {a['name']} (@{a['username']})\n"
        f"💼 Working Balance: <b>{a['working_balance']:.2f} ETB</b>\n"
        f"📥 Approved Deposits: {a['total_approved_deposits']:.2f} ETB\n"
        f"📤 Approved Withdrawals: {a['total_approved_withdrawals']:.2f} ETB\n"
        f"💵 Commission: {a['commission_earned']:.2f} ETB\n"
        f"⏳ Pending: {len(pending)}"
    )
    kb = [
        [InlineKeyboardButton("📱 Admin Dashboard", web_app=WebAppInfo(url=ADMIN_URL))],
        [InlineKeyboardButton("⏳ Pending Tx", callback_data="pending_tx"),
         InlineKeyboardButton("👥 Users", callback_data="users")],
        [InlineKeyboardButton("💬 Support", callback_data="support_list"),
         InlineKeyboardButton("📊 Stats", callback_data="agent_stats")],
    ]
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb))

# ============= CALLBACKS =============
async def cb_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    users = get_all_users()
    text = f"👥 <b>Users ({len(users)})</b>\n\n"
    for u in users[:20]:
        text += f"👤 {u['first_name']} | 💰 {u['balance']:.2f} | 🆔 <code>{u['tg_id']}</code>\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_pending_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if not is_owner(q.from_user.id): return
    users = get_pending_users()
    if not users:
        await q.edit_message_text("✅ ምንም ጠባበቂያ የለም")
        return
    text = "⏳ <b>Pending Users</b>\n\n"
    for u in users:
        text += f"👤 {u['first_name']} (@{u['username'] or 'N/A'})\n🆔 <code>{u['tg_id']}</code>\n\n/approve_user {u['tg_id']}\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_agents(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    agents = get_all_agents()
    text = "💼 <b>Agents</b>\n\n"
    for a in agents:
        text += f"{'👑' if a['role']=='owner' else '👨‍💼'} {a['name']} (@{a['username']})\n"
        text += f"   💰 {a['working_balance']:.2f} | 💵 {a['commission_earned']:.2f}\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    s = get_stats()
    text = (
        f"📊 <b>Statistics</b>\n\n👥 {s['total']}\n✅ {s['active']}\n🚫 {s['blocked']}\n"
        f"⏳ {s['pending_users']}\n💰 {s['balance']:.2f}\n📥 {s['deposits']:.2f}\n"
        f"📤 {s['withdrawals']:.2f}\n💼 {s['working']:.2f}\n💵 {s['commissions']:.2f}"
    )
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_agent_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    a = get_agent(q.from_user.id)
    text = (
        f"📊 <b>Your Stats</b>\n\n"
        f"💼 Working: {a['working_balance']:.2f}\n📥 Deposits: {a['total_approved_deposits']:.2f}\n"
        f"📤 Withdrawals: {a['total_approved_withdrawals']:.2f}\n💵 Commission: {a['commission_earned']:.2f}"
    )
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_pending_tx(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    txs = get_pending_transactions()
    if not txs:
        await q.edit_message_text("✅ ምንም pending የለም")
        return
    text = "⏳ <b>Pending Transactions</b>\n\n"
    for t in txs[:10]:
        text += f"🔖 {t['ref']} | {t['type'].upper()} {t['amount']:.2f} ETB\n"
        text += f"👤 User: <code>{t['user_tg_id']}</code>\n\n"
        text += f"/approve_tx {t['id']}\n/reject_tx {t['id']}\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_audit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    if not is_owner(q.from_user.id): return
    logs = get_audit_logs(30)
    text = "📜 <b>Audit Logs</b>\n\n"
    for l in logs:
        text += f"• {l['action']} ({l['actor_role']}) → {l['details'][:40]}\n"
    await q.edit_message_text(text, parse_mode="HTML")

async def cb_support_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    msgs = get_open_messages()
    if not msgs:
        await q.edit_message_text("✅ ምንም መልእክት የለም")
        return
    text = "💬 <b>Support Messages</b>\n\n"
    for m in msgs[:10]:
        text += f"🎫 #{m['id']} | 🆔 <code>{m['user_tg_id']}</code>\n💬 {m['message'][:80]}\n\n"
    await q.edit_message_text(text, parse_mode="HTML")

# ============= COMMANDS =============
async def cmd_approve_user(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id): return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /approve_user USER_ID")
        return
    uid = int(ctx.args[0])
    approve_user(uid)
    await update.message.reply_text(f"✅ {uid} ተፈቅዷል!")
    try:
        await ctx.bot.send_message(uid, "✅ እንኳን ደህና መጣህ! ሂሳብህ ተከፍቷል 🎉")
    except: pass

async def cmd_approve_tx(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_agent(update.effective_user.id): return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /approve_tx TX_ID")
        return
    tid = int(ctx.args[0])
    rate = float(get_setting("commission_rate", "10"))
    result = approve_transaction(tid, update.effective_user.id, rate)
    if result is None:
        await update.message.reply_text("❌ Transaction አልተገኘም")
        return
    if isinstance(result, dict) and result.get("error") == "insufficient_working_balance":
        await update.message.reply_text("❌ Working balance በቂ አይደለም!")
        return
    await update.message.reply_text(f"✅ Tx #{tid} ተፈቅዷል!")
    try:
        await ctx.bot.send_message(result["user_tg_id"], f"✅ Deposit/Withdraw ተፈቅዷል!\n💰 {result['amount']:.2f} ETB")
    except: pass

async def cmd_reject_tx(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_agent(update.effective_user.id): return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /reject_tx TX_ID")
        return
    tid = int(ctx.args[0])
    result = reject_transaction(tid)
    if not result:
        await update.message.reply_text("❌ Transaction አልተገኘም")
        return
    await update.message.reply_text(f"❌ Tx #{tid} ተከልክሏል")

async def cmd_users(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_agent(update.effective_user.id): return
    users = get_all_users()
    text = f"👥 <b>Users ({len(users)})</b>\n\n"
    for u in users[:20]:
        text += f"👤 {u['first_name']} | 💰 {u['balance']:.2f} | 🆔 <code>{u['tg_id']}</code>\n"
    await update.message.reply_text(text, parse_mode="HTML")

async def cmd_allocate(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id): return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /allocate AGENT_TG_ID AMOUNT")
        return
    agent_id = int(ctx.args[0]); amt = float(ctx.args[1])
    add_working_balance(agent_id, amt, update.effective_user.id)
    await update.message.reply_text(f"✅ {agent_id} +{amt:.2f} ETB working fund")
    try: await ctx.bot.send_message(agent_id, f"💼 Working Fund +{amt:.2f} ETB ተጨምሯል!")
    except: pass

async def cmd_setcommission(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id): return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /setcommission 10")
        return
    rate = float(ctx.args[0])
    set_setting("commission_rate", rate)
    await update.message.reply_text(f"✅ Commission rate: {rate}%")

async def cmd_broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id): return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /broadcast MESSAGE")
        return
    msg = " ".join(ctx.args)
    users = get_all_users()
    sent = 0
    for u in users:
        try:
            await ctx.bot.send_message(u["tg_id"], f"📢 {msg}")
            sent += 1
        except: pass
    await update.message.reply_text(f"✅ {sent} ተልኳል")

async def cmd_reply(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_agent(update.effective_user.id): return
    if len(ctx.args) < 2:
        await update.message.reply_text("አጠቃቀም: /reply MSG_ID MESSAGE")
        return
    mid = int(ctx.args[0]); msg = " ".join(ctx.args[1:])
    reply_message(mid, msg)
    await update.message.reply_text("✅ Reply sent")
    msgs = get_open_messages()
    for m in msgs:
        if m["id"] == mid:
            try: await ctx.bot.send_message(m["user_tg_id"], f"📩 <b>ምላሽ:</b>\n\n{msg}", parse_mode="HTML")
            except: pass

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if is_agent(u.id): return
    if update.message.text:
        await ctx.bot.send_message(OWNER_ID, f"📩 Message from {u.first_name} (@{u.username}):\n{update.message.text}")

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("approve_user", cmd_approve_user))
    app.add_handler(CommandHandler("approve_tx", cmd_approve_tx))
    app.add_handler(CommandHandler("reject_tx", cmd_reject_tx))
    app.add_handler(CommandHandler("users", cmd_users))
    app.add_handler(CommandHandler("allocate", cmd_allocate))
    app.add_handler(CommandHandler("setcommission", cmd_setcommission))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CommandHandler("reply", cmd_reply))
    app.add_handler(CallbackQueryHandler(cb_users, pattern="^users$"))
    app.add_handler(CallbackQueryHandler(cb_pending_users, pattern="^pending_users$"))
    app.add_handler(CallbackQueryHandler(cb_agents, pattern="^agents$"))
    app.add_handler(CallbackQueryHandler(cb_stats, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(cb_agent_stats, pattern="^agent_stats$"))
    app.add_handler(CallbackQueryHandler(cb_pending_tx, pattern="^pending_tx$"))
    app.add_handler(CallbackQueryHandler(cb_audit, pattern="^audit$"))
    app.add_handler(CallbackQueryHandler(cb_support_list, pattern="^support_list$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Agent Bot ተጀምሯል ✅")
    app.run_polling()

if __name__ == "__main__":
    main()
