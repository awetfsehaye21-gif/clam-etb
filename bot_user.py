import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from db import (
    init_db, create_user, get_user, get_user_by_id,
    get_agent, get_all_agents, get_setting
)

BOT_TOKEN = "9295241850:AAEniis9h4n8wNFLE05GR_QBdMAZCX1yNxM"
ADMIN_ID = 8697347468
WEBAPP_URL = "https://awetfsehaye21-gif.github.io/clam-etb/"

DEPOSIT_AMOUNT, DEPOSIT_AGENT = range(2)

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    user = create_user(u.id, u.username, u.first_name)
    if user["status"] == "pending":
        await update.message.reply_text(
            f"⏳ <b>እንኳን ደህና መጣህ!</b>\n\n"
            f"👤 {user['first_name']}\n🆔 User ID: <code>{user['user_id']}</code>\n\n"
            f"ጥያቄህ ወደ Admin ተልኳል።\nእርስዎ ሲፈቀዱ ማሳወቂያ ይደርስዎታል።",
            parse_mode="HTML"
        )
        await ctx.bot.send_message(
            ADMIN_ID,
            f"🆕 <b>አዲስ ተጠቃሚ</b>\n\n"
            f"👤 {u.first_name} (@{u.username or 'N/A'})\n"
            f"🆔 <code>{u.id}</code>\n"
            f"💳 User ID: <code>{user['user_id']}</code>\n\n"
            f"ለማፅደቅ: /approve_user {u.id}",
            parse_mode="HTML"
        )
        return
    if user["blocked"]:
        await update.message.reply_text("🚫 አካውንትዎ ታግዷል። ድጋፍ ያግኙ።")
        return
    kb = [
        [InlineKeyboardButton("📱 Open Web App", web_app=WebAppInfo(url=WEBAPP_URL))],
        [InlineKeyboardButton("💰 ብር ማየት", callback_data="balance"),
         InlineKeyboardButton("💵 ብር ማስገባት", callback_data="deposit")],
        [InlineKeyboardButton("💸 ብር ማውጣት", callback_data="withdraw"),
         InlineKeyboardButton("📩 ድጋፍ", callback_data="support")],
        [InlineKeyboardButton("ℹ️ እርዳታ", callback_data="help")]
    ]
    await update.message.reply_text(
        f"👋 <b>እንኳን ደህና መጣህ {user['first_name']}!</b>\n\n"
        f"🆔 User ID: <code>{user['user_id']}</code>\n"
        f"💰 Balance: <b>{user['balance']:.2f} ETB</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(kb)
    )

async def cb_balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    u = get_user(q.from_user.id)
    await q.edit_message_text(
        f"💰 <b>Balance</b>\n\n"
        f"💳 <b>{u['balance']:.2f} ETB</b>\n\n"
        f"📥 ጠቅላላ ተቀብሏል: {u['total_deposits']:.2f} ETB\n"
        f"📤 ጠቅላላ ወጪ: {u['total_withdrawals']:.2f} ETB\n"
        f"🆔 User ID: <code>{u['user_id']}</code>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
    )

async def cb_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    u = get_user(q.from_user.id)
    kb = [
        [InlineKeyboardButton("💰 ብር ማየት", callback_data="balance"),
         InlineKeyboardButton("💵 ብር ማስገባት", callback_data="deposit")],
        [InlineKeyboardButton("💸 ብር ማውጣት", callback_data="withdraw"),
         InlineKeyboardButton("📩 ድጋፍ", callback_data="support")],
    ]
    await q.edit_message_text(
        f"🏠 <b>ዋና ምናሌ</b>\n\n💰 Balance: <b>{u['balance']:.2f} ETB</b>",
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)
    )

async def cb_deposit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    await q.edit_message_text(
        "💵 <b>ብር ማስገባት</b>\n\nመጠን ያስገቡ (ቢያንስ 10 ETB)፦",
        parse_mode="HTML"
    )
    return DEPOSIT_AMOUNT

async def dep_amount(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        amt = float(update.message.text)
    except:
        await update.message.reply_text("❌ ትክክለኛ ቁጥር ያስገቡ")
        return DEPOSIT_AMOUNT
    if amt < float(get_setting("min_deposit", "10")):
        await update.message.reply_text(f"❌ ቢያንስ {get_setting('min_deposit','10')} ETB")
        return DEPOSIT_AMOUNT
    ctx.user_data["dep_amt"] = amt
    agents = [a for a in get_all_agents() if a["role"] == "admin"]
    kb = [[InlineKeyboardButton(f"{a['username']}", callback_data=f"depagent_{a['tg_id']}")] for a in agents]
    await update.message.reply_text(
        f"💰 <b>{amt:.2f} ETB</b>\n\nAgent ይምረጡ፦",
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)
    )
    return DEPOSIT_AGENT

async def dep_agent(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    agent_tg_id = int(q.data.split("_")[1])
    amt = ctx.user_data.get("dep_amt", 0)
    agent = get_agent(agent_tg_id)
    await q.edit_message_text(
        f"✅ <b>Deposit ጥያቄ</b>\n\n💰 {amt:.2f} ETB\n👤 Agent: {agent['username']}\n\n"
        f"እባክዎ {agent['username']} ጋር ይነጋገሩ።\n"
        f"Agent ሲያረጋግጥ ብር ይጨመራል።",
        parse_mode="HTML"
    )
    await ctx.bot.send_message(
        agent_tg_id,
        f"📩 <b>አዲስ Deposit ጥያቄ</b>\n\n"
        f"👤 {q.from_user.first_name} (@{q.from_user.username or 'N/A'})\n"
        f"🆔 <code>{q.from_user.id}</code>\n💰 {amt:.2f} ETB",
        parse_mode="HTML"
    )
    return ConversationHandler.END

async def cb_withdraw(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    u = get_user(q.from_user.id)
    await q.edit_message_text(
        f"💸 <b>ብር ማውጣት</b>\n\n"
        f"💰 Balance: {u['balance']:.2f} ETB\n"
        f"⚠️ ቢያንስ {get_setting('min_withdraw','350')} ETB\n\n"
        f"ለማውጣት /withdraw [amount] ይላኩ\n"
        f"ለምሳሌ: /withdraw 350",
        parse_mode="HTML"
    )

async def cb_support(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    await q.edit_message_text(
        "📩 <b>ድጋፍ</b>\n\nማንኛውም መልእክትዎን ይላኩ።\n"
        "Agent በቅርቡ ይመልስልዎታል።",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
    )

async def cb_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    await q.edit_message_text(
        "ℹ️ <b>እርዳታ</b>\n\n"
        "💰 /balance - ብር ማየት\n"
        "💵 /deposit - ብር ማስገባት\n"
        "💸 /withdraw - ብር ማውጣት\n"
        "📩 ማንኛውም ጥያቄ → Support",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 ወደ ኋላ", callback_data="menu")]])
    )

async def cmd_balance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    if not u or u["status"] != "active":
        await update.message.reply_text("⏳ ጥያቄዎ በመጠባበቅ ላይ ነው")
        return
    await update.message.reply_text(
        f"💰 <b>Balance</b>\n\n💳 <b>{u['balance']:.2f} ETB</b>\n"
        f"🆔 User ID: <code>{u['user_id']}</code>",
        parse_mode="HTML"
    )

async def cmd_withdraw(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    if not u or u["status"] != "active":
        await update.message.reply_text("⏳ ጥያቄዎ በመጠባበቅ ላይ ነው")
        return
    if not ctx.args:
        await update.message.reply_text("አጠቃቀም: /withdraw 350")
        return
    try:
        amt = float(ctx.args[0])
    except:
        await update.message.reply_text("❌ ትክክለኛ ቁጥር")
        return
    min_w = float(get_setting("min_withdraw", "350"))
    if amt < min_w:
        await update.message.reply_text(f"❌ ቢያንስ {min_w} ETB")
        return
    if amt > u["balance"]:
        await update.message.reply_text(f"❌ ብር የለዎትም! Balance: {u['balance']:.2f} ETB")
        return
    from db import deduct_balance, add_transaction
    deduct_balance(u.id, amt)
    tid, ref = add_transaction(u.id, "withdraw", amt, "Telebirr", 0, "", u["phone"] or "")
    await update.message.reply_text(
        f"✅ <b>Withdraw ጥያቄ ተልኳል!</b>\n\n"
        f"💰 {amt:.2f} ETB\n🔖 Ref: <code>{ref}</code>\n\n"
        f"Agent ሲያረጋግጥ ገንዘብ ይላካል።",
        parse_mode="HTML"
    )
    await ctx.bot.send_message(
        ADMIN_ID,
        f"💸 <b>Withdraw ጥያቄ</b>\n\n"
        f"👤 {u['first_name']} | 🆔 <code>{u.id}</code>\n💰 {amt:.2f} ETB\n🔖 {ref}",
        parse_mode="HTML"
    )

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    user = get_user(u.id)
    if not user or user["status"] != "active": return
    from db import add_message
    mid = add_message(u.id, update.message.text)
    await update.message.reply_text("✅ መልእክትዎ ተልኳል። Agent በቅርቡ ይመልስልዎታል።")
    await ctx.bot.send_message(
        ADMIN_ID,
        f"📩 <b>አዲስ መልእክት</b>\n\n👤 {u.first_name} (@{u.username or 'N/A'})\n🆔 <code>{u.id}</code>\n\n💬 {update.message.text}",
        parse_mode="HTML"
    )

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("balance", cmd_balance))
    app.add_handler(CommandHandler("withdraw", cmd_withdraw))
    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(cb_deposit, pattern="^deposit$")],
        states={
            DEPOSIT_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, dep_amount)],
            DEPOSIT_AGENT: [CallbackQueryHandler(dep_agent, pattern="^depagent_")],
        },
        fallbacks=[CommandHandler("start", start)],
    ))
    app.add_handler(CallbackQueryHandler(cb_balance, pattern="^balance$"))
    app.add_handler(CallbackQueryHandler(cb_menu, pattern="^menu$"))
    app.add_handler(CallbackQueryHandler(cb_withdraw, pattern="^withdraw$"))
    app.add_handler(CallbackQueryHandler(cb_support, pattern="^support$"))
    app.add_handler(CallbackQueryHandler(cb_help, pattern="^help$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("User Bot ተጀምሯል ✅")
    app.run_polling()

if __name__ == "__main__":
    main()
