#!/usr/bin/env python3
"""
=============================================================
  FREE TOOL HUBS - TELEGRAM QUIZ BOT  (AI-Powered)
  Website: https://freetoolhubs.com
  Questions: Auto-generated daily by Claude AI
=============================================================
"""

import os
import logging
from datetime import datetime, time as dtime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, JobQueue
)
from question_generator import QuestionBank, generate_daily_questions, TOPICS

# ── CONFIG ────────────────────────────────────────────────
BOT_TOKEN    = os.getenv("BOT_TOKEN",   "YOUR_BOT_TOKEN_HERE")
CHANNEL_ID   = os.getenv("CHANNEL_ID",  "@YourChannelUsername")
WEBSITE_URL  = "https://freetoolhubs.com"
WEBSITE_NAME = "FreeToolHubs"

TOPIC_NAMES = {
    "current_affairs" : "📰 Current Affairs",
    "history"         : "🏛️ History",
    "geography"       : "🌍 Geography",
    "polity"          : "⚖️ Polity & Constitution",
    "economy"         : "💹 Economy",
    "science"         : "🔬 Science & Technology",
    "environment"     : "🌿 Environment & Ecology",
    "art_culture"     : "🎭 Art & Culture",
    "ssc_math"        : "🔢 SSC Mathematics",
    "ssc_english"     : "📝 SSC English",
    "ssc_reasoning"   : "🧠 Reasoning & Aptitude",
    "computer"        : "💻 Computer & IT",
}

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# ── GLOBAL STATE ──────────────────────────────────────────
question_bank    = QuestionBank()
user_scores      = {}
question_counter = {"count": 0, "today": 0}
promo_index      = {"i": 0}

PROMO_MESSAGES = [
    f"🌟 *क्या आप जानते हैं?*\n\n{WEBSITE_NAME} पर 100+ Free Tools!\n\n✅ PDF Tools\n✅ Image Converter\n✅ Word Counter\n✅ Text Tools\n\n👉 {WEBSITE_URL}\n\n#FreeTools #UPSC #SSC",
    f"📚 *Students के लिए FREE Tools!*\n\n{WEBSITE_URL} पर:\n🔧 PDF Convert FREE\n🖼️ Image Edit करें\n📝 100+ Online Tools\n\nसब बिल्कुल FREE! 🎉\n\n#StudyTools #GovtExam",
    f"💡 *Exam की तैयारी आसान करें!*\n\n{WEBSITE_NAME}:\n• Notes बनाना Easy\n• PDF Convert FREE\n• 100+ Tools\n\n🔗 {WEBSITE_URL}\n\n#UPSC2025 #SSCExam",
    f"🏆 *Top Students यही Use करते हैं!*\n\n{WEBSITE_NAME} — India's Best Free Tool Hub\n\n🚀 {WEBSITE_URL}\n\n#CurrentAffairs #GK",
]

# ── JOB: POST QUESTION ────────────────────────────────────
async def post_question_job(context: ContextTypes.DEFAULT_TYPE):
    question_counter["count"] += 1
    question_counter["today"] += 1
    q_num = question_counter["count"]

    if q_num % 10 == 0:
        idx = promo_index["i"] % len(PROMO_MESSAGES)
        promo_index["i"] += 1
        try:
            await context.bot.send_message(chat_id=CHANNEL_ID, text=PROMO_MESSAGES[idx], parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Promo error: {e}")
        return

    topic_keys = list(TOPICS.keys())
    topic = topic_keys[(q_num - 1) % len(topic_keys)]
    q, topic = question_bank.get_question(topic)
    if not q:
        return

    diff_emoji = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}.get(q.get("difficulty","medium"), "🟡")

    try:
        await context.bot.send_poll(
            chat_id=CHANNEL_ID,
            question=f"{diff_emoji} {TOPIC_NAMES.get(topic,topic)} | Q.{q_num}\n\n{q['question']}",
            options=q["options"],
            type="quiz",
            correct_option_id=q["answer"],
            explanation=f"✅ {q.get('explanation','')}\n\n🔗 {WEBSITE_URL}",
            is_anonymous=True,
            open_period=30,
        )
        logger.info(f"Posted Q.{q_num} [{topic}] | Bank: {question_bank.total_count()}")
    except Exception as e:
        logger.error(f"Poll error: {e}")

# ── JOB: AI GENERATION (2 AM daily) ──────────────────────
async def daily_generate_job(context: ContextTypes.DEFAULT_TYPE):
    logger.info("AI question generation starting...")
    try:
        new_count = await generate_daily_questions(questions_per_topic=15)
        question_bank.reload()
        await context.bot.send_message(
            chat_id=CHANNEL_ID,
            text=f"🤖 *AI Update!*\n\n✨ {new_count} naaye questions generate hue!\n📚 Total Bank: {question_bank.total_count()}\n\nAaj ke quiz ke liye tayaar! 💪\n🔗 {WEBSITE_URL}",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Generation error: {e}")

# ── JOB: DAILY WELCOME (6 AM) ─────────────────────────────
async def daily_welcome(context: ContextTypes.DEFAULT_TYPE):
    question_counter["today"] = 0
    today = datetime.now().strftime("%d %B %Y")
    msg = (
        f"🌅 *Good Morning! Aaj ka Quiz shuru!*\n\n"
        f"📅 {today}\n📚 Bank: *{question_bank.total_count()} Questions*\n\n"
        f"Topics: Current Affairs | History | Geography\nPolity | Economy | Science\n"
        f"Environment | Art | SSC Math | English | Reasoning | Computer\n\n"
        f"*Aaj 50 Questions aayenge! ✅*\n\n🛠️ {WEBSITE_URL}\n\n#UPSC2025 #SSCExam #DailyGK"
    )
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text=msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Welcome error: {e}")

# ── JOB: NIGHTLY SUMMARY (11 PM) ─────────────────────────
async def nightly_summary(context: ContextTypes.DEFAULT_TYPE):
    msg = (
        f"🌙 *Aaj ka Quiz Complete!*\n\n"
        f"✅ {question_counter['today']} Questions post hue\n"
        f"📚 Total Bank: {question_bank.total_count()}\n"
        f"🤖 Kal AI aur questions banayega!\n\n"
        f"🔧 {WEBSITE_URL}\n\n#GoodNight #UPSC #SSC"
    )
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text=msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Nightly error: {e}")

# ── COMMANDS ──────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"👋 *FreeToolHubs Quiz Bot!*\n\n🤖 AI-Powered — Roz naaye questions!\n"
        f"📚 Bank: *{question_bank.total_count()} Questions*\n\n"
        f"/quiz — Random question\n/topic — Topic choose karo\n"
        f"/score — Apna score\n/leaderboard — Top players\n"
        f"/stats — Bank stats\n/tools — Free Tools\n\n🌐 {WEBSITE_URL}",
        parse_mode="Markdown"
    )

async def quiz_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q, topic = question_bank.get_question()
    if not q:
        await update.message.reply_text("❌ Questions nahi mile. Baad mein try karein.")
        return
    diff_emoji = {"easy":"🟢","medium":"🟡","hard":"🔴"}.get(q.get("difficulty","medium"),"🟡")
    await context.bot.send_poll(
        chat_id=update.effective_chat.id,
        question=f"{diff_emoji} {TOPIC_NAMES.get(topic,topic)}\n\n{q['question']}",
        options=q["options"], type="quiz",
        correct_option_id=q["answer"],
        explanation=f"✅ {q.get('explanation','')}\n\n🔗 {WEBSITE_URL}",
        is_anonymous=False, open_period=30,
    )

async def topic_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = question_bank.stats()
    keyboard, row = [], []
    for t, name in TOPIC_NAMES.items():
        count = stats.get(t,{}).get("total",0)
        row.append(InlineKeyboardButton(f"{name} ({count})", callback_data=f"topic_{t}"))
        if len(row) == 2:
            keyboard.append(row); row = []
    if row: keyboard.append(row)
    await update.message.reply_text(
        "📚 *Topic choose karo:*\n_(brackets = available questions)_",
        reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
    )

async def topic_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    topic = query.data.replace("topic_", "")
    q, topic = question_bank.get_question(topic)
    if not q:
        await query.edit_message_text("❌ Is topic mein questions nahi hain.")
        return
    diff_emoji = {"easy":"🟢","medium":"🟡","hard":"🔴"}.get(q.get("difficulty","medium"),"🟡")
    await context.bot.send_poll(
        chat_id=update.effective_chat.id,
        question=f"{diff_emoji} {TOPIC_NAMES.get(topic,topic)}\n\n{q['question']}",
        options=q["options"], type="quiz",
        correct_option_id=q["answer"],
        explanation=f"✅ {q.get('explanation','')}\n\n🔗 {WEBSITE_URL}",
        is_anonymous=False, open_period=30,
    )

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = question_bank.stats()
    lines = [f"📊 *Question Bank Stats*\n\nTotal: *{question_bank.total_count()}*\n"]
    for t, name in TOPIC_NAMES.items():
        s = stats.get(t, {})
        lines.append(f"{name}: {s.get('static',0)} static + 🤖{s.get('generated',0)} AI = {s.get('total',0)}")
    lines.append(f"\n🤖 AI roz naaye questions add karta hai!\n🔗 {WEBSITE_URL}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

async def tools_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("🌐 Visit FreeToolHubs", url=WEBSITE_URL)]]
    await update.message.reply_text(
        f"🛠️ *FreeToolHubs — 100+ Free Tools!*\n\n✅ PDF, Image, Text, Password tools\n\n👉 {WEBSITE_URL}",
        parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def score_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid, name = update.effective_user.id, update.effective_user.first_name
    if uid not in user_scores:
        user_scores[uid] = {"name": name, "correct": 0, "total": 0}
    s = user_scores[uid]
    pct = round(s["correct"]/s["total"]*100) if s["total"] else 0
    await update.message.reply_text(
        f"📊 *Score: {name}*\n\n✅ Correct: {s['correct']}\n📝 Total: {s['total']}\n🎯 Accuracy: {pct}%\n\n🔗 {WEBSITE_URL}",
        parse_mode="Markdown"
    )

async def leaderboard_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not user_scores:
        await update.message.reply_text("Abhi koi score nahi. /quiz se shuru karein!")
        return
    top = sorted(user_scores.items(), key=lambda x: x[1]["correct"], reverse=True)[:10]
    medals = ["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
    lines = ["🏆 *Leaderboard*\n"] + [f"{medals[i]} {d['name']} — {d['correct']}" for i,(_, d) in enumerate(top)]
    lines.append(f"\n🔗 {WEBSITE_URL}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")

# ── MAIN ──────────────────────────────────────────────────
def main():
    logger.info(f"Bot starting | Bank: {question_bank.total_count()} questions")
    app = Application.builder().token(BOT_TOKEN).build()

    for cmd, handler in [
        ("start", start), ("quiz", quiz_command), ("topic", topic_command),
        ("tools", tools_command), ("score", score_command),
        ("leaderboard", leaderboard_command), ("stats", stats_command),
    ]:
        app.add_handler(CommandHandler(cmd, handler))

    app.add_handler(CallbackQueryHandler(topic_callback, pattern="^topic_"))

    jq: JobQueue = app.job_queue
    jq.run_daily(daily_welcome,      time=dtime(6, 0))
    jq.run_daily(daily_generate_job, time=dtime(2, 0))
    jq.run_daily(nightly_summary,    time=dtime(23, 0))

    INTERVAL = 28 * 60
    for i in range(50):
        jq.run_repeating(post_question_job, interval=24*60*60,
                         first=5*60 + i*INTERVAL, name=f"q_{i}")

    logger.info("All jobs scheduled. Polling...")
    app.run_polling(allowed_updates=["message","callback_query","poll_answer"])

if __name__ == "__main__":
    main()
