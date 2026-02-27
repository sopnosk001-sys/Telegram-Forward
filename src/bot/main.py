import os
import asyncio
import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from telethon import TelegramClient, events

# Logging setup
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants (Using the ones provided by the user)
API_ID = 30158256
API_HASH = '547889500d1e8399c3da0a8ecff5f461'
BOT_TOKEN = '8468878569:AAGOCTKXZdx7Ut8jAkS38qwtSo0h_ZMuGoA'

# Conversation states
PHONE, OTP, SRC_CHANNEL, DEST_CHANNEL, CONFIRM = range(5)

# User data storage (In-memory for simplicity)
user_sessions = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [KeyboardButton("লগইন (Login)")],
        [KeyboardButton("স্টার্ট ফরোয়ার্ড (Start Forward)")]
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("স্বাগতম! নিচের বাটন থেকে একটি অপশন বেছে নিন।", reply_markup=reply_markup)

async def login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("আপনার টেলিগ্রাম নম্বরটি দিন (যেমন: +88017XXXXXXXX):")
    return PHONE

async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    phone = update.message.text
    context.user_data['phone'] = phone
    
    # Session file named after user ID
    session_name = f"session_{update.effective_user.id}"
    client = TelegramClient(session_name, API_ID, API_HASH)
    await client.connect()
    
    try:
        sent_code = await client.send_code_request(phone)
        context.user_data['phone_code_hash'] = sent_code.phone_code_hash
        user_sessions[update.effective_user.id] = client
        await update.message.reply_text("আপনার টেলিগ্রামে একটি OTP পাঠানো হয়েছে। সেটি এখানে দিন:")
        return OTP
    except Exception as e:
        await update.message.reply_text(f"ত্রুটি: {str(e)}")
        await client.disconnect()
        return ConversationHandler.END

async def get_otp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    otp = update.message.text
    phone = context.user_data['phone']
    phone_code_hash = context.user_data['phone_code_hash']
    client = user_sessions.get(update.effective_user.id)
    
    try:
        await client.sign_in(phone, otp, phone_code_hash=phone_code_hash)
        await update.message.reply_text("লগইন সফল হয়েছে! (Login Successful)")
        return ConversationHandler.END
    except Exception as e:
        await update.message.reply_text(f"লগইন ব্যর্থ হয়েছে: {str(e)}")
        return ConversationHandler.END

async def forward_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in user_sessions:
        # Try to reconnect if session exists but client not in memory
        session_name = f"session_{update.effective_user.id}"
        if os.path.exists(f"{session_name}.session"):
             client = TelegramClient(session_name, API_ID, API_HASH)
             await client.connect()
             if await client.is_user_authorized():
                 user_sessions[update.effective_user.id] = client
             else:
                 await update.message.reply_text("আগে লগইন করুন।")
                 return ConversationHandler.END
        else:
            await update.message.reply_text("আগে লগইন করুন।")
            return ConversationHandler.END
            
    await update.message.reply_text("যেই চ্যানেল থেকে ফরোয়ার্ড করতে চান তার ইউজারনেম দিন (যেমন: @source_channel):")
    return SRC_CHANNEL

async def get_src(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['src'] = update.message.text
    await update.message.reply_text("যেই চ্যানেলে ফরোয়ার্ড করতে চান তার ইউজারনেম দিন (যেমন: @dest_channel):")
    return DEST_CHANNEL

async def get_dest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['dest'] = update.message.text
    src = context.user_data['src']
    dest = update.message.text
    await update.message.reply_text(f"আপনি কি {src} থেকে {dest}-এ ফরোয়ার্ড করতে চান? কনফার্ম করতে 'yes' লিখুন।")
    return CONFIRM

async def confirm_forward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text.lower() == 'yes':
        src = context.user_data['src']
        dest = context.user_data['dest']
        client = user_sessions.get(update.effective_user.id)
        
        @client.on(events.NewMessage(chats=src))
        async def handler(event):
            try:
                await client.send_message(dest, event.message)
            except Exception as e:
                logger.error(f"Forwarding error: {e}")
        
        await update.message.reply_text(f"অটোমেটিক ফরোয়ার্ডিং চালু হয়েছে: {src} -> {dest}")
        
        # Keep the client running for events
        # In a real app, this should be handled by a persistent task
        asyncio.create_task(client.run_until_disconnected())
        
    else:
        await update.message.reply_text("বাতিল করা হয়েছে।")
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("অপারেশন বাতিল করা হয়েছে।")
    return ConversationHandler.END

if __name__ == '__main__':
    application = ApplicationBuilder().token(BOT_TOKEN).build()
    
    conv_handler = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex('^লগইন \(Login\)$'), login_start),
            MessageHandler(filters.Regex('^স্টার্ট ফরোয়ার্ড \(Start Forward\)$'), forward_start)
        ],
        states={
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
            OTP: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_otp)],
            SRC_CHANNEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_src)],
            DEST_CHANNEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_dest)],
            CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, confirm_forward)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    application.add_handler(CommandHandler('start', start))
    application.add_handler(conv_handler)
    
    print("Bot is starting...")
    application.run_polling()
