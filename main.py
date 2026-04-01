

import os
import re
import json
import glob
import sqlite3
import logging
import asyncio
import subprocess
import time
from datetime import datetime
from pathlib import Path

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    InputMediaVideo, InputMediaPhoto
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

# ==================== CONFIGURATION ====================
BOT_TOKEN = "8065522223:AAEnKIG1uz5cPHIczpe7t1hn_mj-3-7qrd8"
ADMIN_IDS = [6079129363]
BASE_DIR = Path(__file__).resolve().parent
COOKIES_FILE = str(BASE_DIR / "cookies.txt")
DOWNLOAD_DIR = str(BASE_DIR / "downloads")
DB_FILE = str(BASE_DIR / "bot_database.db")
MAX_FILE_SIZE = 50 * 1024 * 1024

# ==================== LOGGING ==========================
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ==================== LOCALIZATION =====================
LANGUAGES = {
    "en": {
        "welcome": "🎬 <b>Media Saver Bot</b>\n\nSend me any video or photo link and I'll download it!\n\n<b>Supported platforms:</b>\n• YouTube, TikTok, Instagram, Pinterest, Snapchat\n• Twitter/X, Facebook, Reddit, Vimeo\n• And 1000+ more sites!\n\n<b>Commands:</b>\n/album — View your saved media\n/search — Search in your album\n/lang — Change language\n/help — Show help",
        "downloading": "⏬ Downloading...",
        "download_success": "✅ Downloaded successfully!",
        "download_error": "❌ Download failed: {error}",
        "no_url": "Please send a valid URL.",
        "added_to_album": "✅ Added to your album!",
        "already_in_album": "ℹ️ Already in your album.",
        "album_empty": "Your album is empty. Send links to save them!",
        "album_title": "📁 <b>Your Album</b> (Page {page}/{total})",
        "search_prompt": "🔍 Send me a keyword to search in your album:",
        "search_empty": "No results found for: {query}",
        "search_results": "🔍 <b>Search results for:</b> {query}",
        "lang_changed": "✅ Language changed to English",
        "choose_lang": "🌐 Choose your language:",
        "removed_from_album": "🗑 Removed from album.",
        "login_success": "✅ Login successful! Cookies saved.",
        "login_failed": "❌ Login failed: {error}",
        "login_usage": "Usage: /login username password",
        "login_admin_only": "⚠️ Only admins can use this command.",
        "login_in_progress": "🔄 Logging in...",
        "cookies_status_ok": "✅ Cookies file exists and is ready.",
        "cookies_status_no": "❌ No cookies file found. Use /login to create one.",
        "logout_success": "✅ Cookies file deleted.",
        "subscribe_required": "📢 <b>Please subscribe to our channel first!</b>\n\nJoin the channel below, then press \"✅ Check Subscription\" to continue.",
        "subscribe_button": "📢 Subscribe to Channel",
        "check_sub_button": "✅ Check Subscription",
        "subscribe_success": "✅ Subscription verified! Processing your request...",
        "subscribe_failed": "❌ You haven't subscribed yet. Please join the channel first.",
        "channel_set": "✅ Required channel set to: {channel}",
        "channel_removed": "✅ Required channel removed. Users no longer need to subscribe.",
        "channel_usage": "Usage:\n/setchannel @channel_username — Set required channel\n/setchannel off — Remove requirement",
    },
    "uz": {
        "welcome": "🎬 <b>Media Saqlovchi Bot</b>\n\nMenga video yoki rasm havolasini yuboring!\n\n<b>Qo'llab-quvvatlanadigan platformalar:</b>\n• YouTube, TikTok, Instagram, Pinterest, Snapchat\n• Twitter/X, Facebook, Reddit, Vimeo\n• Va 1000+ boshqa saytlar!\n\n<b>Buyruqlar:</b>\n/album — Saqlangan medialaringiz\n/search — Albomdan qidirish\n/lang — Tilni o'zgartirish\n/help — Yordam",
        "downloading": "⏬ Yuklanmoqda...",
        "download_success": "✅ Muvaffaqiyatli yuklandi!",
        "download_error": "❌ Yuklab olishda xatolik: {error}",
        "no_url": "Iltimos, to'g'ri havola yuboring.",
        "added_to_album": "✅ Albomga qo'shildi!",
        "already_in_album": "ℹ️ Allaqachon albomda mavjud.",
        "album_empty": "Albomingiz bo'sh. Havolalar yuboring!",
        "album_title": "📁 <b>Albomingiz</b> (Sahifa {page}/{total})",
        "search_prompt": "🔍 Qidirish uchun kalit so'z yuboring:",
        "search_empty": "Topilmadi: {query}",
        "search_results": "🔍 <b>Qidiruv natijalari:</b> {query}",
        "lang_changed": "✅ Til o'zbek tiliga o'zgartirildi",
        "choose_lang": "🌐 Tilni tanlang:",
        "removed_from_album": "🗑 Albomdan o'chirildi.",
        "login_success": "✅ Muvaffaqiyatli kirdingiz! Cookies saqlandi.",
        "login_failed": "❌ Kirish xatosi: {error}",
        "login_usage": "Foydalanish: /login username parol",
        "login_admin_only": "⚠️ Faqat adminlar.",
        "login_in_progress": "🔄 Kirilmoqda...",
        "cookies_status_ok": "✅ Cookies fayli mavjud.",
        "cookies_status_no": "❌ Cookies topilmadi. /login ishlating.",
        "logout_success": "✅ Cookies o'chirildi.",
        "subscribe_required": "📢 <b>Avval kanalimizga obuna bo'ling!</b>\n\nQuyidagi kanalga qo'shiling, keyin \"✅ Obunani tekshirish\" tugmasini bosing.",
        "subscribe_button": "📢 Kanalga obuna bo'lish",
        "check_sub_button": "✅ Obunani tekshirish",
        "subscribe_success": "✅ Obuna tasdiqlandi! So'rovingiz bajarilmoqda...",
        "subscribe_failed": "❌ Siz hali obuna bo'lmagansiz. Avval kanalga qo'shiling.",
        "channel_set": "✅ Majburiy kanal o'rnatildi: {channel}",
        "channel_removed": "✅ Majburiy kanal olib tashlandi.",
        "channel_usage": "Foydalanish:\n/setchannel @kanal_nomi — Kanal o'rnatish\n/setchannel off — Olib tashlash",
    },
    "ru": {
        "welcome": "🎬 <b>Бот для сохранения медиа</b>\n\nОтправьте ссылку на видео или фото!\n\n<b>Платформы:</b>\n• YouTube, TikTok, Instagram, Pinterest, Snapchat\n• Twitter/X, Facebook, Reddit, Vimeo\n• И 1000+ сайтов!\n\n<b>Команды:</b>\n/album — Сохранённые медиа\n/search — Поиск\n/lang — Сменить язык\n/help — Помощь",
        "downloading": "⏬ Скачиваю...",
        "download_success": "✅ Успешно скачано!",
        "download_error": "❌ Ошибка: {error}",
        "no_url": "Отправьте корректную ссылку.",
        "added_to_album": "✅ Добавлено в альбом!",
        "already_in_album": "ℹ️ Уже в альбоме.",
        "album_empty": "Альбом пуст.",
        "album_title": "📁 <b>Альбом</b> (Стр. {page}/{total})",
        "search_prompt": "🔍 Ключевое слово:",
        "search_empty": "Не найдено: {query}",
        "search_results": "🔍 <b>Результаты:</b> {query}",
        "lang_changed": "✅ Язык: русский",
        "choose_lang": "🌐 Выберите язык:",
        "removed_from_album": "🗑 Удалено.",
        "login_success": "✅ Вход выполнен! Cookies сохранены.",
        "login_failed": "❌ Ошибка входа: {error}",
        "login_usage": "Использование: /login username пароль",
        "login_admin_only": "⚠️ Только для админов.",
        "login_in_progress": "🔄 Входим...",
        "cookies_status_ok": "✅ Cookies готов.",
        "cookies_status_no": "❌ Cookies не найден.",
        "logout_success": "✅ Cookies удалён.",
        "subscribe_required": "📢 <b>Сначала подпишитесь на канал!</b>\n\nВступите в канал ниже, затем нажмите \"✅ Проверить подписку\".",
        "subscribe_button": "📢 Подписаться на канал",
        "check_sub_button": "✅ Проверить подписку",
        "subscribe_success": "✅ Подписка подтверждена! Обрабатываю запрос...",
        "subscribe_failed": "❌ Вы ещё не подписаны. Сначала вступите в канал.",
        "channel_set": "✅ Обязательный канал: {channel}",
        "channel_removed": "✅ Обязательный канал удалён.",
        "channel_usage": "Использование:\n/setchannel @канал — Установить\n/setchannel off — Убрать",
    }
}

def get_text(user_id: int, key: str, **kwargs) -> str:
    lang = get_user_lang(user_id)
    text = LANGUAGES.get(lang, LANGUAGES["en"]).get(key, LANGUAGES["en"].get(key, key))
    if kwargs:
        text = text.format(**kwargs)
    return text


def _cookie_has_instagram_session(cookie_path: str) -> bool:
    if not os.path.exists(cookie_path):
        return False
    try:
        with open(cookie_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        return any('instagram.com' in line.lower() and 'sessionid' in line.lower() for line in lines)
    except Exception:
        return False


def _cookie_status_details(cookie_path: str):
    if not os.path.exists(cookie_path):
        return False, 'file not found'
    size = os.path.getsize(cookie_path)
    if size < 100:
        return False, 'file too small'
    if not _cookie_has_instagram_session(cookie_path):
        return False, 'sessionid not found'
    return True, 'ok'


# ==================== DATABASE =========================
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            language TEXT DEFAULT 'en',
            is_banned INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS downloads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            url TEXT,
            title TEXT,
            platform TEXT,
            thumbnail TEXT,
            description TEXT,
            file_id TEXT,
            media_type TEXT DEFAULT 'video',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS albums (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            download_id INTEGER,
            added_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (download_id) REFERENCES downloads(id)
        );
        CREATE TABLE IF NOT EXISTS bot_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE IF NOT EXISTS sub_bypass (
            user_id INTEGER PRIMARY KEY,
            bypass_at REAL
        );
    ''')
    # Add media_type column if missing (for existing databases)
    try:
        c.execute("ALTER TABLE downloads ADD COLUMN media_type TEXT DEFAULT 'video'")
    except:
        pass
    conn.commit()
    conn.close()

def ensure_user(user):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)',
              (user.id, user.username, user.first_name))
    conn.commit()
    conn.close()

def get_user_lang(user_id: int) -> str:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT language FROM users WHERE user_id = ?', (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 'en'

def set_user_lang(user_id: int, lang: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('UPDATE users SET language = ? WHERE user_id = ?', (lang, user_id))
    conn.commit()
    conn.close()

def is_banned(user_id: int) -> bool:
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT is_banned FROM users WHERE user_id = ?', (user_id,))
    row = c.fetchone()
    conn.close()
    return row[0] == 1 if row else False

def save_download(user_id, url, title, platform, thumbnail, description, file_id, media_type='video'):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''INSERT INTO downloads (user_id, url, title, platform, thumbnail, description, file_id, media_type)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
              (user_id, url, title, platform, thumbnail, description, file_id, media_type))
    download_id = c.lastrowid
    conn.commit()
    conn.close()
    return download_id

def add_to_album(user_id, download_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT id FROM albums WHERE user_id = ? AND download_id = ?', (user_id, download_id))
    if c.fetchone():
        conn.close()
        return False
    c.execute('INSERT INTO albums (user_id, download_id) VALUES (?, ?)', (user_id, download_id))
    conn.commit()
    conn.close()
    return True

def remove_from_album(user_id, download_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('DELETE FROM albums WHERE user_id = ? AND download_id = ?', (user_id, download_id))
    conn.commit()
    conn.close()

def get_album(user_id, page=1, per_page=5):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM albums WHERE user_id = ?', (user_id,))
    total = c.fetchone()[0]
    total_pages = max(1, (total + per_page - 1) // per_page)
    offset = (page - 1) * per_page
    c.execute('''SELECT d.id, d.title, d.platform, d.url, d.thumbnail, d.description, d.file_id, d.media_type
                 FROM albums a JOIN downloads d ON a.download_id = d.id
                 WHERE a.user_id = ? ORDER BY a.added_at DESC LIMIT ? OFFSET ?''',
              (user_id, per_page, offset))
    rows = c.fetchall()
    conn.close()
    return rows, total_pages

def search_album(user_id, query):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''SELECT d.id, d.title, d.platform, d.url, d.thumbnail, d.description, d.file_id, d.media_type
                 FROM albums a JOIN downloads d ON a.download_id = d.id
                 WHERE a.user_id = ? AND (d.title LIKE ? OR d.description LIKE ?)
                 ORDER BY a.added_at DESC LIMIT 20''',
              (user_id, f'%{query}%', f'%{query}%'))
    rows = c.fetchall()
    conn.close()
    return rows


# ==================== CHANNEL SUBSCRIPTION =============
def get_required_channel() -> str:
    """Returns the required channel username (e.g. @channel) or None."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT value FROM bot_settings WHERE key = 'required_channel'")
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def set_required_channel(channel: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO bot_settings (key, value) VALUES ('required_channel', ?)", (channel,))
    conn.commit()
    conn.close()

def remove_required_channel():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM bot_settings WHERE key = 'required_channel'")
    conn.commit()
    conn.close()

def set_sub_bypass(user_id: int):
    """Mark that this user was shown the subscribe prompt. After 10 min, bypass."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO sub_bypass (user_id, bypass_at) VALUES (?, ?)",
              (user_id, time.time() + 600))  # 10 minutes from now
    conn.commit()
    conn.close()

def can_bypass_sub(user_id: int) -> bool:
    """Check if 10 minutes have passed since the user was first prompted."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT bypass_at FROM sub_bypass WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    conn.close()
    if not row:
        return False
    return time.time() >= row[0]

def clear_sub_bypass(user_id: int):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM sub_bypass WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()


async def check_user_subscribed(bot, user_id: int, channel: str) -> bool:
    """Check if user is a member of the required channel."""
    try:
        member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
        return member.status in ('member', 'administrator', 'creator')
    except Exception as e:
        logger.warning(f"Could not check subscription for {user_id} in {channel}: {e}")
        return False


async def enforce_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Returns True if the user can proceed, False if they need to subscribe first."""
    user = update.effective_user

    # Admins always bypass
    if user.id in ADMIN_IDS:
        return True

    channel = get_required_channel()
    if not channel:
        return True  # No channel set

    # Check if already subscribed
    if await check_user_subscribed(context.bot, user.id, channel):
        return True

    # Store the original message text so we can process it after verification
    original_text = update.message.text or ''
    context.user_data['pending_url'] = original_text

    # Build channel link
    channel_link = f"https://t.me/{channel.lstrip('@')}"

    keyboard = [
        [InlineKeyboardButton(get_text(user.id, "subscribe_button"), url=channel_link)],
        [InlineKeyboardButton(get_text(user.id, "check_sub_button"), callback_data="check_subscription")]
    ]

    await update.message.reply_text(
        get_text(user.id, "subscribe_required"),
        parse_mode='HTML',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return False


# ==================== URL DETECTION ====================
URL_PATTERN = re.compile(
    r'https?://(?:www\.|m\.|vm\.|vt\.)?'
    r'(?:youtube\.com|youtu\.be|tiktok\.com|instagram\.com|'
    r'pinterest\.com|pin\.it|snapchat\.com|'
    r'twitter\.com|x\.com|facebook\.com|fb\.watch|'
    r'reddit\.com|vimeo\.com|dailymotion\.com|'
    r'twitch\.tv|streamable\.com|v\.redd\.it|'
    r'rumble\.com|odysee\.com|bitchute\.com|'
    r't\.me|linkedin\.com|threads\.net)'
    r'[^\s<>\"\']*',
    re.IGNORECASE
)

def detect_platform(url: str) -> str:
    platforms = {
        'youtube.com': 'YouTube', 'youtu.be': 'YouTube',
        'tiktok.com': 'TikTok', 'instagram.com': 'Instagram',
        'pinterest.com': 'Pinterest', 'pin.it': 'Pinterest',
        'snapchat.com': 'Snapchat',
        'twitter.com': 'Twitter/X', 'x.com': 'Twitter/X',
        'facebook.com': 'Facebook', 'fb.watch': 'Facebook',
        'reddit.com': 'Reddit', 'v.redd.it': 'Reddit',
        'vimeo.com': 'Vimeo', 'dailymotion.com': 'Dailymotion',
        'twitch.tv': 'Twitch', 'streamable.com': 'Streamable',
        'rumble.com': 'Rumble', 'odysee.com': 'Odysee',
        'bitchute.com': 'BitChute', 't.me': 'Telegram',
        'linkedin.com': 'LinkedIn', 'threads.net': 'Threads',
    }
    for domain, name in platforms.items():
        if domain in url.lower():
            return name
    return 'Other'

def _is_photo_extension(filepath: str) -> bool:
    return filepath.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.tif', '.tiff', '.heic', '.heif'))

def _is_video_extension(filepath: str) -> bool:
    return filepath.lower().endswith(('.mp4', '.webm', '.mkv', '.mov', '.avi', '.flv'))

# ==================== LOGIN / COOKIES ==================
async def login_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    if user.id not in ADMIN_IDS:
        await update.message.reply_text(get_text(user.id, "login_admin_only"))
        return
    if not context.args or len(context.args) < 2:
        await update.message.reply_text(get_text(user.id, "login_usage"))
        return

    username = context.args[0]
    password = " ".join(context.args[1:])
    await update.message.reply_text(get_text(user.id, "login_in_progress"))

    try:
        cmd = [
            "yt-dlp", "--username", username, "--password", password,
            "--cookies", COOKIES_FILE, "--skip-download", "--no-check-certificates",
            "https://www.instagram.com/accounts/login/"
        ]
        process = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        _stdout, stderr = await process.communicate()

        cookies_ok, cookies_reason = _cookie_status_details(COOKIES_FILE)

        if not cookies_ok:
            try:
                import instaloader
                L = instaloader.Instaloader()
                L.login(username, password)
                import http.cookiejar
                cookie_jar = http.cookiejar.MozillaCookieJar(COOKIES_FILE)
                for cookie in L.context._session.cookies:
                    cookie_jar.set_cookie(cookie)
                cookie_jar.save(ignore_discard=True, ignore_expires=True)
            except Exception as e:
                logger.error(f"Instaloader login failed: {e}")

            cookies_ok, cookies_reason = _cookie_status_details(COOKIES_FILE)

        if cookies_ok:
            await update.message.reply_text(get_text(user.id, "login_success"))
        else:
            error_msg = stderr.decode(errors="ignore") if stderr else ""
            if os.path.exists(COOKIES_FILE):
                os.remove(COOKIES_FILE)
            await update.message.reply_text(
                get_text(user.id, "login_failed", error=f"{cookies_reason}. {error_msg[:160]}"[:200])
            )
    except Exception as e:
        logger.error(f"Login error: {e}")
        await update.message.reply_text(get_text(user.id, "login_failed", error=str(e)[:200]))


async def cookies_status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    if user.id not in ADMIN_IDS:
        await update.message.reply_text(get_text(user.id, "login_admin_only"))
        return
    cookies_ok, cookies_reason = _cookie_status_details(COOKIES_FILE)
    if cookies_ok:
        size = os.path.getsize(COOKIES_FILE)
        modified = datetime.fromtimestamp(os.path.getmtime(COOKIES_FILE)).strftime('%Y-%m-%d %H:%M')
        await update.message.reply_text(
            get_text(user.id, "cookies_status_ok") + f"\n📄 Size: {size} bytes\n🕐 Updated: {modified}"
        )
    else:
        await update.message.reply_text(
            get_text(user.id, "cookies_status_no") + f"\nReason: {cookies_reason}"
        )


async def logout_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    if user.id not in ADMIN_IDS:
        await update.message.reply_text(get_text(user.id, "login_admin_only"))
        return
    if os.path.exists(COOKIES_FILE):
        os.remove(COOKIES_FILE)
    await update.message.reply_text(get_text(user.id, "logout_success"))


# ==================== METADATA EXTRACTION ==============
async def _extract_metadata_ytdlp(url: str, cookies_ok: bool) -> dict:
    """Extract metadata (title, description, hashtags) using yt-dlp without downloading."""
    import yt_dlp

    ydl_opts = {
        'skip_download': True,
        'noplaylist': True,
        'no_warnings': True,
        'socket_timeout': 15,
    }
    if cookies_ok:
        ydl_opts['cookiefile'] = COOKIES_FILE

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            title = info.get('title', '')
            description = info.get('description', '') or ''
            tags = info.get('tags', []) or []
            uploader = info.get('uploader', '') or info.get('channel', '') or ''

            # Build hashtag string
            hashtags = ''
            if tags:
                hashtags = ' '.join(f'#{t.replace(" ", "_")}' for t in tags[:15])

            # Also extract hashtags from description
            desc_hashtags = re.findall(r'#\w+', description)
            if desc_hashtags and not hashtags:
                hashtags = ' '.join(desc_hashtags[:15])

            return {
                'title': title[:200] if title else '',
                'description': description[:1500] if description else '',
                'hashtags': hashtags[:500] if hashtags else '',
                'uploader': uploader[:100] if uploader else '',
            }
    except Exception as e:
        logger.info(f"Metadata extraction failed: {e}")
        return {'title': '', 'description': '', 'hashtags': '', 'uploader': ''}


def _build_caption(metadata: dict, platform: str, media_type: str, file_count: int = 1) -> str:
    """Build a rich caption with description and hashtags."""
    type_emoji = "🖼" if media_type == 'photo' else "🎬"
    parts = []

    title = metadata.get('title', '')
    uploader = metadata.get('uploader', '')
    description = metadata.get('description', '')
    hashtags = metadata.get('hashtags', '')

    # Header
    if title:
        parts.append(f"{type_emoji} <b>{title}</b>")
    else:
        parts.append(f"{type_emoji} <b>{platform} media</b>")

    parts.append(f"📱 {platform}")

    if uploader:
        parts.append(f"👤 {uploader}")

    if file_count > 1:
        parts.append(f"📎 {file_count} files")

    # Description (trimmed)
    if description:
        # Remove URLs from description to keep it clean
        clean_desc = re.sub(r'https?://\S+', '', description).strip()
        if clean_desc:
            parts.append(f"\n{clean_desc[:400]}")

    # Hashtags
    if hashtags:
        parts.append(f"\n{hashtags}")

    # Add bot watermark for all media
    parts.append("\n📥 @fastsaveas_bot")

    caption = '\n'.join(parts)
    return caption[:1024]  # Telegram caption limit


# ==================== MEDIA DOWNLOAD ==================
async def download_media(url: str) -> list:
    """Download video or photo(s). Returns a LIST of result dicts.
    Each dict has: title, description, thumbnail, filename, platform, url, media_type."""
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    platform = detect_platform(url)
    cookies_ok, _ = _cookie_status_details(COOKIES_FILE)
    metadata = None
    is_tiktok = 'tiktok.com' in url.lower()

    if is_tiktok:
        # TikTok: ALWAYS use yt-dlp (for both videos and photo slideshows)
        # Step 1: Extract metadata first for description/hashtags
        try:
            metadata = await _extract_metadata_ytdlp(url, cookies_ok)
        except Exception as e:
            logger.warning(f"TikTok metadata extraction failed: {e}")

        # Step 2: Try yt-dlp for video
        try:
            logger.info(f"Trying yt-dlp for TikTok: {url}")
            result = await _download_with_ytdlp(url, cookies_ok, metadata)
            if result:
                logger.info(f"yt-dlp TikTok success: {result.get('filename', 'unknown')}")
                return [result]
        except Exception as e:
            logger.warning(f"yt-dlp TikTok video failed: {e}")

        # Step 3: Try TikTok photo slideshow via yt-dlp
        try:
            logger.info(f"Trying yt-dlp TikTok slideshow: {url}")
            results = await _download_tiktok_slideshow(url, cookies_ok, metadata)
            if results:
                logger.info(f"TikTok slideshow success: {len(results)} photos")
                return results
        except Exception as e:
            logger.warning(f"TikTok slideshow failed: {e}")

        # Step 4: Thumbnail fallback
        try:
            result = await _download_thumbnail_only(url, cookies_ok, metadata)
            if result:
                return [result]
        except Exception as e:
            logger.info(f"thumbnail-only failed: {e}")

        raise RuntimeError(f"Could not download TikTok media. Make sure the link is valid and public.")

    # Non-TikTok: gallery-dl first, then yt-dlp
    # Step 1: Try gallery-dl FIRST (better for multi-image posts like Instagram carousels)
    try:
        logger.info(f"Trying gallery-dl for: {url}")
        results = await _download_with_gallery_dl(url, cookies_ok, metadata)
        if results:
            logger.info(f"gallery-dl success: {len(results)} files")
            return results
    except Exception as e:
        logger.warning(f"gallery-dl failed: {e}")

    # Step 2: Try yt-dlp (works for videos on all platforms)
    try:
        logger.info(f"Trying yt-dlp for: {url}")
        result = await _download_with_ytdlp(url, cookies_ok, metadata)
        if result:
            logger.info(f"yt-dlp success: {result.get('filename', 'unknown')}")
            return [result]
    except Exception as e:
        error_str = str(e)
        logger.warning(f"yt-dlp failed: {error_str[:200]}")
        if 'instagram.com' in url.lower() and ('login required' in error_str.lower() or 'rate-limit' in error_str.lower()):
            raise RuntimeError("Instagram session expired. Run /logout then /login, or update cookies.txt")

    # Step 3: Try yt-dlp with --write-thumbnail only (extract just the image)
    try:
        result = await _download_thumbnail_only(url, cookies_ok, metadata)
        if result:
            return [result]
    except Exception as e:
        logger.info(f"thumbnail-only failed: {e}")

    raise RuntimeError(f"Could not download media from {platform}. Make sure the link is valid and public.")


async def _download_with_ytdlp(url: str, cookies_ok: bool, metadata: dict = None) -> dict:
    """Try downloading with yt-dlp. Returns result dict or None."""
    import yt_dlp
    import concurrent.futures

    def _sync_download():
        return _sync_ytdlp_download(url, cookies_ok, metadata)

    loop = asyncio.get_event_loop()
    try:
        result = await asyncio.wait_for(
            loop.run_in_executor(None, _sync_download),
            timeout=120  # 2 minute timeout
        )
        return result
    except asyncio.TimeoutError:
        logger.error(f"yt-dlp timed out for {url}")
        raise RuntimeError("Download timed out (120s)")


def _sync_ytdlp_download(url: str, cookies_ok: bool, metadata: dict = None) -> dict:
    """Synchronous yt-dlp download (runs in executor)."""
    import yt_dlp

    ydl_opts = {
        'outtmpl': os.path.join(DOWNLOAD_DIR, '%(id)s.%(ext)s'),
        'format': 'best[filesize<50M]/best',
        'noplaylist': True,
        'no_warnings': True,
        'writethumbnail': True,
        'socket_timeout': 30,
        'retries': 3,
    }

    if cookies_ok:
        ydl_opts['cookiefile'] = COOKIES_FILE

    if 'instagram.com' in url.lower():
        ydl_opts['http_headers'] = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36'
        }
    elif 'tiktok.com' in url.lower():
        ydl_opts['http_headers'] = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.tiktok.com/',
        }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

        # Extract metadata from yt-dlp info, fallback to pre-fetched metadata
        title = info.get('title', 'Untitled')
        description = info.get('description', '') or ''
        uploader = info.get('uploader', '') or info.get('channel', '') or ''
        tags = info.get('tags', []) or []
        thumbnail = info.get('thumbnail', '')

        # Build hashtags from tags
        hashtags = ''
        if tags:
            hashtags = ' '.join(f'#{t.replace(" ", "_")}' for t in tags[:15])

        # Also extract hashtags from description
        if not hashtags and description:
            desc_hashtags = re.findall(r'#\w+', description)
            if desc_hashtags:
                hashtags = ' '.join(desc_hashtags[:15])

        # Use pre-fetched metadata if available and richer
        if metadata:
            if metadata.get('title') and not title:
                title = metadata['title']
            if metadata.get('hashtags') and not hashtags:
                hashtags = metadata['hashtags']
            if metadata.get('description') and not description:
                description = metadata['description']
            if metadata.get('uploader') and not uploader:
                uploader = metadata['uploader']

        # Build full description with hashtags
        full_description = ''
        if hashtags:
            full_description = hashtags
        if description:
            clean_desc = re.sub(r'https?://\S+', '', description).strip()
            # Remove hashtags from description text to avoid duplication
            if hashtags:
                clean_desc = re.sub(r'#\w+', '', clean_desc).strip()
            if clean_desc:
                full_description = f"{full_description}\n\n{clean_desc[:500]}" if full_description else clean_desc[:500]

        filename = ydl.prepare_filename(info)

        # Check if file exists, try common extensions
        if not os.path.exists(filename):
            base = filename.rsplit('.', 1)[0]
            for ext in ['mp4', 'webm', 'mkv', 'mov', 'jpg', 'jpeg', 'png', 'webp']:
                alt = f"{base}.{ext}"
                if os.path.exists(alt):
                    filename = alt
                    break

        if not os.path.exists(filename):
            return None

        media_type = 'photo' if _is_photo_extension(filename) else 'video'

        return {
            'title': title[:200],
            'description': full_description[:1000] if full_description else '',
            'thumbnail': thumbnail,
            'filename': filename,
            'platform': detect_platform(url),
            'url': url,
            'media_type': media_type,
        }


async def _download_tiktok_slideshow(url: str, cookies_ok: bool, metadata: dict = None) -> list:
    """Download TikTok photo slideshow using yt-dlp. Returns list of photo dicts."""
    import yt_dlp
    import urllib.request

    dl_dir = os.path.join(DOWNLOAD_DIR, 'tiktok_slideshow_temp')
    os.makedirs(dl_dir, exist_ok=True)

    # Clean temp dir
    for f in glob.glob(os.path.join(dl_dir, '*')):
        try:
            os.remove(f)
        except:
            pass

    ydl_opts = {
        'skip_download': True,
        'noplaylist': True,
        'no_warnings': True,
        'socket_timeout': 30,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.tiktok.com/',
        },
    }
    if cookies_ok:
        ydl_opts['cookiefile'] = COOKIES_FILE

    loop = asyncio.get_event_loop()

    def _extract():
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False)

    info = await asyncio.wait_for(loop.run_in_executor(None, _extract), timeout=60)

    # TikTok slideshows have 'images' in entries or thumbnails list
    image_urls = []

    # Method 1: Check for entries (playlist-like)
    if 'entries' in info:
        for entry in info['entries']:
            thumb = entry.get('url') or entry.get('thumbnail', '')
            if thumb:
                image_urls.append(thumb)

    # Method 2: Check for images field (some yt-dlp versions)
    if not image_urls and info.get('thumbnails'):
        # Filter for high-res images (TikTok slideshow images)
        for t in info['thumbnails']:
            t_url = t.get('url', '')
            if t_url and ('muscdn' in t_url or 'tiktokcdn' in t_url):
                image_urls.append(t_url)

    # Method 3: Check requested_formats
    if not image_urls and info.get('requested_formats'):
        for fmt in info['requested_formats']:
            if fmt.get('vcodec') == 'none' or _is_photo_extension(fmt.get('url', '')):
                image_urls.append(fmt['url'])

    if not image_urls:
        return None

    # Extract metadata
    title = info.get('title', 'TikTok slideshow')
    description = info.get('description', '') or ''
    tags = info.get('tags', []) or []
    uploader = info.get('uploader', '') or ''

    hashtags = ''
    if tags:
        hashtags = ' '.join(f'#{t.replace(" ", "_")}' for t in tags[:15])
    if not hashtags and description:
        desc_hashtags = re.findall(r'#\w+', description)
        if desc_hashtags:
            hashtags = ' '.join(desc_hashtags[:15])

    # Use pre-fetched metadata if richer
    if metadata:
        if metadata.get('title') and not title:
            title = metadata['title']
        if metadata.get('hashtags') and not hashtags:
            hashtags = metadata['hashtags']
        if metadata.get('description') and not description:
            description = metadata['description']

    full_description = ''
    if hashtags:
        full_description = hashtags
    if description:
        clean_desc = re.sub(r'https?://\S+', '', description).strip()
        if hashtags:
            clean_desc = re.sub(r'#\w+', '', clean_desc).strip()
        if clean_desc:
            full_description = f"{full_description}\n\n{clean_desc[:500]}" if full_description else clean_desc[:500]

    # Download all images
    results = []
    for i, img_url in enumerate(image_urls):
        try:
            ext = 'jpg'
            if '.png' in img_url:
                ext = 'png'
            elif '.webp' in img_url:
                ext = 'webp'

            img_path = os.path.join(DOWNLOAD_DIR, f"tiktok_slide_{int(time.time())}_{i}.{ext}")

            req = urllib.request.Request(img_url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://www.tiktok.com/',
            })
            with urllib.request.urlopen(req, timeout=30) as resp:
                with open(img_path, 'wb') as f:
                    f.write(resp.read())

            if os.path.exists(img_path) and os.path.getsize(img_path) > 0:
                slide_title = f"{title}" if len(image_urls) == 1 else f"{title} ({i+1}/{len(image_urls)})"
                results.append({
                    'title': slide_title[:200],
                    'description': full_description[:1000] if full_description else '',
                    'thumbnail': '',
                    'filename': img_path,
                    'platform': 'TikTok',
                    'url': url,
                    'media_type': 'photo',
                })
        except Exception as e:
            logger.warning(f"Failed to download TikTok slide {i}: {e}")

    return results if results else None


async def _download_with_gallery_dl(url: str, cookies_ok: bool, metadata: dict = None) -> list:
    """Download using gallery-dl (great for photos from Instagram, Pinterest, Twitter).
    Returns a LIST of result dicts (one per file) to support multi-image posts."""
    dl_dir = os.path.join(DOWNLOAD_DIR, 'gallery_dl_temp')
    os.makedirs(dl_dir, exist_ok=True)

    # Clean temp dir
    for f in glob.glob(os.path.join(dl_dir, '*')):
        try:
            os.remove(f)
        except:
            pass
    # Also clean subdirectories
    import shutil
    for item in os.listdir(dl_dir):
        item_path = os.path.join(dl_dir, item)
        if os.path.isdir(item_path):
            shutil.rmtree(item_path, ignore_errors=True)

    # Try to get metadata JSON from gallery-dl
    cmd_meta = [
        'gallery-dl', url, '--dump-json',
    ]
    if cookies_ok:
        cmd_meta.extend(['--cookies', COOKIES_FILE])

    gallery_description = ''
    gallery_hashtags = ''
    gallery_title = ''

    try:
        process_meta = await asyncio.create_subprocess_exec(
            *cmd_meta, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout_meta, _ = await process_meta.communicate()
        if stdout_meta:
            json_text = stdout_meta.decode(errors='ignore')
            # gallery-dl outputs one JSON array per line
            for line in json_text.strip().split('\n'):
                try:
                    data = json.loads(line)
                    if isinstance(data, list) and len(data) >= 3 and isinstance(data[2], dict):
                        meta = data[2]
                        if not gallery_description:
                            gallery_description = meta.get('description', '') or meta.get('caption', '') or meta.get('content', '') or ''
                        if not gallery_title:
                            gallery_title = meta.get('title', '') or meta.get('username', '') or ''
                        # Extract hashtags from description
                        if gallery_description and not gallery_hashtags:
                            found_tags = re.findall(r'#\w+', gallery_description)
                            if found_tags:
                                gallery_hashtags = ' '.join(found_tags[:15])
                except (json.JSONDecodeError, IndexError):
                    continue
    except Exception as e:
        logger.info(f"gallery-dl metadata extraction failed: {e}")

    # Now download
    cmd = [
        'gallery-dl', url,
        '-d', dl_dir,
        '--no-mtime',
        '-o', 'directory=""',
        '-o', 'filename={id}_{num}.{extension}',
    ]

    if cookies_ok:
        cmd.extend(['--cookies', COOKIES_FILE])

    process = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await process.communicate()

    if process.returncode != 0:
        err = stderr.decode(errors='ignore')
        logger.error(f"gallery-dl error: {err[:200]}")
        raise RuntimeError(f"gallery-dl failed: {err[:100]}")

    # Find ALL downloaded files
    files = []
    for root, dirs, filenames in os.walk(dl_dir):
        for fn in sorted(filenames):
            fp = os.path.join(root, fn)
            if os.path.getsize(fp) > 0:
                files.append(fp)

    if not files:
        raise RuntimeError("gallery-dl downloaded no files")

    platform = detect_platform(url)
    results = []

    # Build combined description from all sources
    final_description = ''
    if metadata and metadata.get('hashtags'):
        final_description = metadata['hashtags']
    elif gallery_hashtags:
        final_description = gallery_hashtags

    desc_text = ''
    if metadata and metadata.get('description'):
        desc_text = metadata['description']
    elif gallery_description:
        desc_text = gallery_description

    if desc_text:
        clean_desc = re.sub(r'https?://\S+', '', desc_text).strip()
        if clean_desc:
            final_description = f"{final_description}\n\n{clean_desc[:500]}" if final_description else clean_desc[:500]

    final_title = ''
    if metadata and metadata.get('title'):
        final_title = metadata['title']
    elif gallery_title:
        final_title = gallery_title

    for i, file_path in enumerate(files):
        # Move each file to main download dir
        new_path = os.path.join(DOWNLOAD_DIR, os.path.basename(file_path))
        # Avoid name collisions
        if os.path.exists(new_path):
            base, ext = os.path.splitext(new_path)
            new_path = f"{base}_{i}{ext}"
        os.rename(file_path, new_path)

        media_type = 'photo' if _is_photo_extension(new_path) else 'video'

        if final_title:
            title = f"{final_title}" if len(files) == 1 else f"{final_title} ({i+1}/{len(files)})"
        else:
            title = f"{platform} media {i+1}/{len(files)}" if len(files) > 1 else f"{platform} media"

        results.append({
            'title': title[:200],
            'description': final_description[:1000] if final_description else '',
            'thumbnail': '',
            'filename': new_path,
            'platform': platform,
            'url': url,
            'media_type': media_type,
        })

    return results


async def _download_thumbnail_only(url: str, cookies_ok: bool, metadata: dict = None) -> dict:
    """Last resort: use yt-dlp to get just metadata + thumbnail image."""
    import yt_dlp

    ydl_opts = {
        'outtmpl': os.path.join(DOWNLOAD_DIR, '%(id)s_thumb.%(ext)s'),
        'skip_download': True,
        'writethumbnail': True,
        'noplaylist': True,
        'socket_timeout': 15,
    }

    if cookies_ok:
        ydl_opts['cookiefile'] = COOKIES_FILE

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

        title = metadata.get('title') or info.get('title', 'Untitled') if metadata else info.get('title', 'Untitled')
        description = metadata.get('description') or info.get('description', '') if metadata else info.get('description', '')
        hashtags = metadata.get('hashtags', '') if metadata else ''
        thumbnail_url = info.get('thumbnail', '')

        full_description = ''
        if hashtags:
            full_description = hashtags
        if description:
            clean_desc = re.sub(r'https?://\S+', '', description).strip()
            if clean_desc:
                full_description = f"{full_description}\n\n{clean_desc[:500]}" if full_description else clean_desc[:500]

        # Download thumbnail image directly
        if thumbnail_url:
            import urllib.request
            thumb_path = os.path.join(DOWNLOAD_DIR, f"{info.get('id', 'unknown')}_thumb.jpg")
            urllib.request.urlretrieve(thumbnail_url, thumb_path)

            if os.path.exists(thumb_path) and os.path.getsize(thumb_path) > 0:
                return {
                    'title': title[:200],
                    'description': full_description[:1000] if full_description else '',
                    'thumbnail': thumbnail_url,
                    'filename': thumb_path,
                    'platform': detect_platform(url),
                    'url': url,
                    'media_type': 'photo',
                }

    return None


# ==================== HANDLERS ========================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    await update.message.reply_text(get_text(user.id, "welcome"), parse_mode='HTML')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    await update.message.reply_text(get_text(user.id, "welcome"), parse_mode='HTML')

async def lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    keyboard = [
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
         InlineKeyboardButton("🇺🇿 O'zbek", callback_data="lang_uz"),
         InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")]
    ]
    await update.message.reply_text(get_text(user.id, "choose_lang"), reply_markup=InlineKeyboardMarkup(keyboard))

async def album_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    await show_album_page(update, context, user.id, 1)

async def show_album_page(update_or_query, context, user_id, page):
    rows, total_pages = get_album(user_id, page)
    if not rows:
        text = get_text(user_id, "album_empty")
        if hasattr(update_or_query, 'message') and update_or_query.message:
            await update_or_query.message.reply_text(text)
        else:
            await update_or_query.edit_message_text(text)
        return

    text = get_text(user_id, "album_title", page=page, total=total_pages) + "\n\n"
    buttons = []

    for i, row in enumerate(rows, 1):
        did, title, platform, url, thumb, desc, file_id = row[0], row[1], row[2], row[3], row[4], row[5], row[6]
        media_type = row[7] if len(row) > 7 else 'video'

        type_emoji = '🖼' if media_type == 'photo' else '🎬'
        platform_emoji = {'YouTube': '🔴', 'TikTok': '🎵', 'Instagram': '📸', 'Pinterest': '📌',
                 'Twitter/X': '🐦', 'Facebook': '📘', 'Reddit': '🟠'}.get(platform, '🎬')
        text += f"{i}. {type_emoji}{platform_emoji} <b>{title[:50]}</b>\n   📱 {platform}\n\n"
        buttons.append([
            InlineKeyboardButton(f"{'🖼' if media_type == 'photo' else '▶️'} {i}. {title[:20]}", callback_data=f"play_{did}"),
            InlineKeyboardButton("🗑", callback_data=f"delalbum_{did}")
        ])

    nav_buttons = []
    if page > 1:
        nav_buttons.append(InlineKeyboardButton("⬅️", callback_data=f"albumpage_{page-1}"))
    if page < total_pages:
        nav_buttons.append(InlineKeyboardButton("➡️", callback_data=f"albumpage_{page+1}"))
    if nav_buttons:
        buttons.append(nav_buttons)

    markup = InlineKeyboardMarkup(buttons)
    if hasattr(update_or_query, 'message') and update_or_query.message and not hasattr(update_or_query, 'data'):
        await update_or_query.message.reply_text(text, parse_mode='HTML', reply_markup=markup)
    else:
        await update_or_query.edit_message_text(text, parse_mode='HTML', reply_markup=markup)

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    if context.args:
        query = ' '.join(context.args)
        rows = search_album(user.id, query)
        if not rows:
            await update.message.reply_text(get_text(user.id, "search_empty", query=query))
            return
        text = get_text(user.id, "search_results", query=query) + "\n\n"
        buttons = []
        for i, row in enumerate(rows[:10], 1):
            did, title, platform = row[0], row[1], row[2]
            media_type = row[7] if len(row) > 7 else 'video'
            emoji = '🖼' if media_type == 'photo' else '▶️'
            text += f"{i}. <b>{title[:50]}</b> — {platform}\n"
            buttons.append([InlineKeyboardButton(f"{emoji} {title[:25]}", callback_data=f"play_{did}")])
        await update.message.reply_text(text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(buttons))
    else:
        context.user_data['awaiting_search'] = True
        await update.message.reply_text(get_text(user.id, "search_prompt"))


# ==================== CHANNEL COMMAND (ADMIN) ==========
async def setchannel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    if user.id not in ADMIN_IDS:
        await update.message.reply_text(get_text(user.id, "login_admin_only"))
        return

    if not context.args:
        await update.message.reply_text(get_text(user.id, "channel_usage"), parse_mode='HTML')
        return

    arg = context.args[0].strip()

    if arg.lower() == 'off':
        remove_required_channel()
        await update.message.reply_text(get_text(user.id, "channel_removed"))
        return

    # Ensure it starts with @
    if not arg.startswith('@'):
        arg = f'@{arg}'

    # Verify the bot can access this channel
    try:
        chat = await context.bot.get_chat(arg)
        set_required_channel(arg)
        await update.message.reply_text(
            get_text(user.id, "channel_set", channel=f"{arg} ({chat.title})"),
            parse_mode='HTML'
        )
    except Exception as e:
        await update.message.reply_text(
            f"❌ Cannot access channel {arg}. Make sure:\n"
            f"1. The bot is added as admin to the channel\n"
            f"2. The channel username is correct\n\nError: {str(e)[:150]}"
        )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user)
    if is_banned(user.id):
        return

    text = update.message.text or ''

    # Handle search mode
    if context.user_data.get('awaiting_search'):
        context.user_data['awaiting_search'] = False
        rows = search_album(user.id, text)
        if not rows:
            await update.message.reply_text(get_text(user.id, "search_empty", query=text))
            return
        result_text = get_text(user.id, "search_results", query=text) + "\n\n"
        buttons = []
        for i, row in enumerate(rows[:10], 1):
            did, title, platform = row[0], row[1], row[2]
            media_type = row[7] if len(row) > 7 else 'video'
            emoji = '🖼' if media_type == 'photo' else '▶️'
            result_text += f"{i}. <b>{title[:50]}</b> — {platform}\n"
            buttons.append([InlineKeyboardButton(f"{emoji} {title[:25]}", callback_data=f"play_{did}")])
        await update.message.reply_text(result_text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(buttons))
        return

    # Find URLs
    urls = URL_PATTERN.findall(text)
    if not urls:
        await update.message.reply_text(get_text(user.id, "no_url"))
        return

    # Enforce channel subscription before downloading
    can_proceed = await enforce_subscription(update, context)
    if not can_proceed:
        return

    for url in urls[:3]:
        status_msg = await update.message.reply_text(get_text(user.id, "downloading"))

        try:
            results = await download_media(url)

            if not results:
                await status_msg.edit_text(get_text(user.id, "download_error", error="No media found"))
                continue

            # Filter out missing files
            valid_results = []
            for r in results:
                if os.path.exists(r['filename']) and os.path.getsize(r['filename']) <= MAX_FILE_SIZE:
                    valid_results.append(r)
                else:
                    if os.path.exists(r['filename']):
                        os.remove(r['filename'])

            if not valid_results:
                await status_msg.edit_text(get_text(user.id, "download_error", error="Files not found or too large"))
                continue

            # If multiple media files, send as album (media group)
            if len(valid_results) > 1:
                # Build caption from first result's metadata
                first = valid_results[0]
                metadata_for_caption = {
                    'title': first.get('title', ''),
                    'description': first.get('description', ''),
                    'hashtags': '',
                    'uploader': '',
                }
                # Extract hashtags from description if present
                if first.get('description'):
                    found_tags = re.findall(r'#\w+', first['description'])
                    if found_tags:
                        metadata_for_caption['hashtags'] = ' '.join(found_tags[:15])
                        # Remove hashtags from description to avoid duplication
                        clean_desc = re.sub(r'#\w+', '', first['description']).strip()
                        metadata_for_caption['description'] = clean_desc

                album_caption = _build_caption(metadata_for_caption, first['platform'], first['media_type'], len(valid_results))

                # Telegram allows max 10 items per media group
                for chunk_start in range(0, len(valid_results), 10):
                    chunk = valid_results[chunk_start:chunk_start + 10]
                    media_group = []
                    opened_files = []

                    for i, result in enumerate(chunk):
                        f = open(result['filename'], 'rb')
                        opened_files.append(f)

                        # Only first item in first chunk gets caption
                        caption = None
                        if i == 0 and chunk_start == 0:
                            caption = album_caption

                        if result['media_type'] == 'photo':
                            media_group.append(InputMediaPhoto(media=f, caption=caption, parse_mode='HTML' if caption else None))
                        else:
                            media_group.append(InputMediaVideo(media=f, caption=caption, parse_mode='HTML' if caption else None, supports_streaming=True))

                    try:
                        sent_messages = await update.message.reply_media_group(media=media_group)
                    finally:
                        for f in opened_files:
                            f.close()

                    # Save all to database
                    download_ids = []
                    for i, result in enumerate(chunk):
                        file_id = None
                        if i < len(sent_messages):
                            sent = sent_messages[i]
                            if sent.photo:
                                file_id = sent.photo[-1].file_id
                            elif sent.video:
                                file_id = sent.video.file_id

                        download_id = save_download(
                            user.id, url, result['title'], result['platform'],
                            result['thumbnail'], result['description'], file_id, result['media_type']
                        )
                        download_ids.append(download_id)

                # Send "Add all to Album" button after the media group
                keyboard = [[InlineKeyboardButton(
                    f"📁 Add all {len(valid_results)} to Album",
                    callback_data=f"addalbum_multi_{'_'.join(str(d) for d in download_ids)}"
                )]]
                await update.message.reply_text(
                    f"✅ {len(valid_results)} files downloaded!",
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )

            else:
                # Single file
                result = valid_results[0]
                filename = result['filename']

                # Build rich caption
                metadata_for_caption = {
                    'title': result.get('title', ''),
                    'description': result.get('description', ''),
                    'hashtags': '',
                    'uploader': '',
                }
                if result.get('description'):
                    found_tags = re.findall(r'#\w+', result['description'])
                    if found_tags:
                        metadata_for_caption['hashtags'] = ' '.join(found_tags[:15])
                        clean_desc = re.sub(r'#\w+', '', result['description']).strip()
                        metadata_for_caption['description'] = clean_desc

                caption = _build_caption(metadata_for_caption, result['platform'], result['media_type'])

                with open(filename, 'rb') as f:
                    if result['media_type'] == 'photo':
                        sent = await update.message.reply_photo(
                            photo=f, caption=caption, parse_mode='HTML'
                        )
                        file_id = sent.photo[-1].file_id if sent.photo else None
                    else:
                        sent = await update.message.reply_video(
                            video=f, caption=caption, parse_mode='HTML', supports_streaming=True
                        )
                        file_id = sent.video.file_id if sent.video else None

                download_id = save_download(
                    user.id, url, result['title'], result['platform'],
                    result['thumbnail'], result['description'], file_id, result['media_type']
                )
                keyboard = [[InlineKeyboardButton("📁 Add to Album", callback_data=f"addalbum_{download_id}")]]
                try:
                    await sent.edit_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
                except Exception as e:
                    logger.warning(f"Could not edit reply markup: {e}")
                    # Fallback: send album button as separate message
                    try:
                        await update.message.reply_text(
                            get_text(user.id, "added_to_album").replace("Added", "Save"),
                            reply_markup=InlineKeyboardMarkup(keyboard)
                        )
                    except Exception:
                        pass

            await status_msg.delete()

            # Cleanup all files
            for result in valid_results:
                if os.path.exists(result['filename']):
                    os.remove(result['filename'])

        except Exception as e:
            logger.error(f"Download error: {e}")
            await status_msg.edit_text(get_text(user.id, "download_error", error=str(e)[:200]))


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    data = query.data

    if data.startswith("lang_"):
        lang = data.split("_")[1]
        set_user_lang(user.id, lang)
        await query.edit_message_text(get_text(user.id, "lang_changed"))

    elif data == "check_subscription":
        channel = get_required_channel()
        chat_id = query.message.chat_id
        if not channel:
            await query.answer(get_text(user.id, "subscribe_success"), show_alert=True)
            try:
                await query.message.delete()
            except Exception:
                pass
            return

        is_subscribed = await check_user_subscribed(context.bot, user.id, channel)

        if is_subscribed:
            await query.answer(get_text(user.id, "subscribe_success"), show_alert=True)
            try:
                await query.message.delete()
            except Exception:
                pass

            # Process the pending URL if exists
            pending_url = context.user_data.get('pending_url', '')
            if pending_url:
                context.user_data.pop('pending_url', None)
                urls = URL_PATTERN.findall(pending_url)
                if urls:
                    # Send downloading message using bot.send_message (since original message is deleted)
                    status_msg = await context.bot.send_message(chat_id=chat_id, text=get_text(user.id, "downloading"))
                    try:
                        for url in urls[:3]:
                            results = await download_media(url)
                            if not results:
                                continue
                            valid_results = [r for r in results if os.path.exists(r['filename']) and os.path.getsize(r['filename']) <= MAX_FILE_SIZE]
                            if not valid_results:
                                continue

                            if len(valid_results) > 1:
                                first = valid_results[0]
                                meta_cap = {
                                    'title': first.get('title', ''),
                                    'description': first.get('description', ''),
                                    'hashtags': '',
                                    'uploader': '',
                                }
                                if first.get('description'):
                                    ft = re.findall(r'#\w+', first['description'])
                                    if ft:
                                        meta_cap['hashtags'] = ' '.join(ft[:15])
                                        meta_cap['description'] = re.sub(r'#\w+', '', first['description']).strip()
                                album_caption = _build_caption(meta_cap, first['platform'], first['media_type'], len(valid_results))

                                download_ids = []
                                for chunk_start in range(0, len(valid_results), 10):
                                    chunk = valid_results[chunk_start:chunk_start + 10]
                                    media_group = []
                                    opened_files = []
                                    for idx, r in enumerate(chunk):
                                        f = open(r['filename'], 'rb')
                                        opened_files.append(f)
                                        cap = album_caption if idx == 0 and chunk_start == 0 else None
                                        if r['media_type'] == 'photo':
                                            media_group.append(InputMediaPhoto(media=f, caption=cap, parse_mode='HTML' if cap else None))
                                        else:
                                            media_group.append(InputMediaVideo(media=f, caption=cap, parse_mode='HTML' if cap else None, supports_streaming=True))
                                    try:
                                        sent_messages = await context.bot.send_media_group(chat_id=chat_id, media=media_group)
                                    finally:
                                        for f in opened_files:
                                            f.close()
                                    for idx, r in enumerate(chunk):
                                        fid = None
                                        if idx < len(sent_messages):
                                            s = sent_messages[idx]
                                            if s.photo:
                                                fid = s.photo[-1].file_id
                                            elif s.video:
                                                fid = s.video.file_id
                                        did = save_download(user.id, url, r['title'], r['platform'], r['thumbnail'], r['description'], fid, r['media_type'])
                                        download_ids.append(did)

                                kb = [[InlineKeyboardButton(f"📁 Add all {len(valid_results)} to Album", callback_data=f"addalbum_multi_{'_'.join(str(d) for d in download_ids)}")]]
                                await context.bot.send_message(chat_id=chat_id, text=f"✅ {len(valid_results)} files downloaded!", reply_markup=InlineKeyboardMarkup(kb))
                            else:
                                r = valid_results[0]
                                meta_cap = {'title': r.get('title', ''), 'description': r.get('description', ''), 'hashtags': '', 'uploader': ''}
                                if r.get('description'):
                                    ft = re.findall(r'#\w+', r['description'])
                                    if ft:
                                        meta_cap['hashtags'] = ' '.join(ft[:15])
                                        meta_cap['description'] = re.sub(r'#\w+', '', r['description']).strip()
                                cap = _build_caption(meta_cap, r['platform'], r['media_type'])
                                with open(r['filename'], 'rb') as f:
                                    if r['media_type'] == 'photo':
                                        sent = await context.bot.send_photo(chat_id=chat_id, photo=f, caption=cap, parse_mode='HTML')
                                        fid = sent.photo[-1].file_id if sent.photo else None
                                    else:
                                        sent = await context.bot.send_video(chat_id=chat_id, video=f, caption=cap, parse_mode='HTML', supports_streaming=True)
                                        fid = sent.video.file_id if sent.video else None
                                did = save_download(user.id, url, r['title'], r['platform'], r['thumbnail'], r['description'], fid, r['media_type'])
                                kb = [[InlineKeyboardButton("📁 Add to Album", callback_data=f"addalbum_{did}")]]
                                try:
                                    await sent.edit_reply_markup(reply_markup=InlineKeyboardMarkup(kb))
                                except Exception:
                                    try:
                                        await context.bot.send_message(chat_id=chat_id, text="📁", reply_markup=InlineKeyboardMarkup(kb))
                                    except Exception:
                                        pass

                            for r in valid_results:
                                if os.path.exists(r['filename']):
                                    os.remove(r['filename'])

                        await status_msg.delete()
                    except Exception as e:
                        logger.error(f"Post-subscribe download error: {e}")
                        await status_msg.edit_text(get_text(user.id, "download_error", error=str(e)[:200]))
        else:
            await query.answer(get_text(user.id, "subscribe_failed"), show_alert=True)

    elif data.startswith("addalbum_multi_"):
        # Add multiple downloads to album at once
        id_str = data.replace("addalbum_multi_", "")
        download_ids = [int(x) for x in id_str.split("_") if x.isdigit()]
        added = 0
        for did in download_ids:
            if add_to_album(user.id, did):
                added += 1
        if added > 0:
            await query.answer(f"✅ {added} files added to album!", show_alert=True)
        else:
            await query.answer(get_text(user.id, "already_in_album"), show_alert=True)

    elif data.startswith("addalbum_"):
        download_id = int(data.split("_")[1])
        if add_to_album(user.id, download_id):
            await query.answer(get_text(user.id, "added_to_album"), show_alert=True)
        else:
            await query.answer(get_text(user.id, "already_in_album"), show_alert=True)

    elif data.startswith("delalbum_"):
        download_id = int(data.split("_")[1])
        remove_from_album(user.id, download_id)
        await show_album_page(query, context, user.id, 1)

    elif data.startswith("albumpage_"):
        page = int(data.split("_")[1])
        await show_album_page(query, context, user.id, page)

    elif data.startswith("play_"):
        download_id = int(data.split("_")[1])
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute('SELECT file_id, title, description, media_type FROM downloads WHERE id = ?', (download_id,))
        row = c.fetchone()
        conn.close()
        if row and row[0]:
            caption = f"{'🖼' if row[3] == 'photo' else '🎬'} <b>{row[1]}</b>"
            if row[2]:
                caption += f"\n\n{row[2][:800]}"
            caption = caption[:1024]
            if row[3] == 'photo':
                await query.message.reply_photo(photo=row[0], caption=caption, parse_mode='HTML')
            else:
                await query.message.reply_video(video=row[0], caption=caption, parse_mode='HTML')


# ==================== ADMIN COMMANDS ===================
async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM users')
    users = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM downloads')
    downloads = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM albums')
    albums = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM users WHERE is_banned = 1')
    banned = c.fetchone()[0]
    cookies_ok, _ = _cookie_status_details(COOKIES_FILE)
    conn.close()

    channel = get_required_channel()
    channel_info = f"📢 Required channel: {channel}" if channel else "📢 No required channel"

    await update.message.reply_text(
        f"📊 <b>Bot Statistics</b>\n\n👥 Users: {users}\n📥 Downloads: {downloads}\n"
        f"📁 Album entries: {albums}\n🚫 Banned: {banned}\n🍪 Cookies: {'✅' if cookies_ok else '❌'}\n{channel_info}",
        parse_mode='HTML'
    )

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("Usage: /broadcast Your message here")
        return
    msg = ' '.join(context.args)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT user_id FROM users WHERE is_banned = 0')
    users = c.fetchall()
    conn.close()
    sent, failed = 0, 0
    for (uid,) in users:
        try:
            await context.bot.send_message(uid, msg, parse_mode='HTML')
            sent += 1
        except:
            failed += 1
    await update.message.reply_text(f"✅ Sent: {sent} | ❌ Failed: {failed}")

async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("Usage: /ban user_id")
        return
    uid = int(context.args[0])
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('UPDATE users SET is_banned = 1 WHERE user_id = ?', (uid,))
    conn.commit()
    conn.close()
    await update.message.reply_text(f"🚫 User {uid} banned.")

async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    if not context.args:
        await update.message.reply_text("Usage: /unban user_id")
        return
    uid = int(context.args[0])
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('UPDATE users SET is_banned = 0 WHERE user_id = ?', (uid,))
    conn.commit()
    conn.close()
    await update.message.reply_text(f"✅ User {uid} unbanned.")

async def userlist_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS:
        return
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT user_id, username, first_name, is_banned, created_at FROM users ORDER BY created_at DESC LIMIT 20')
    users = c.fetchall()
    conn.close()
    text = "👥 <b>Users (last 20)</b>\n\n"
    for uid, uname, fname, banned, created in users:
        status = "🚫" if banned else "✅"
        text += f"{status} {uid} — @{uname or 'N/A'} ({fname or 'N/A'})\n"
    await update.message.reply_text(text, parse_mode='HTML')


# ==================== MAIN ============================
def main():
    init_db()
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("lang", lang_command))
    app.add_handler(CommandHandler("album", album_command))
    app.add_handler(CommandHandler("search", search_command))
    app.add_handler(CommandHandler("login", login_command))
    app.add_handler(CommandHandler("cookies", cookies_status_command))
    app.add_handler(CommandHandler("logout", logout_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("broadcast", broadcast_command))
    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("unban", unban_command))
    app.add_handler(CommandHandler("userlist", userlist_command))
    app.add_handler(CommandHandler("setchannel", setchannel_command))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot started!")
    app.run_polling(drop_pending_updates=True)


if __name__ == '__main__':
    main()
