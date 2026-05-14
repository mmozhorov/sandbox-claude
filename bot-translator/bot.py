import asyncio
import logging
import os
import tempfile
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString
from deep_translator import GoogleTranslator
from ebooklib import epub, ITEM_DOCUMENT
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("book-translator")

BOT_TOKEN = os.environ["BOT_TOKEN"]
ALLOWED_USERS = {int(x) for x in os.environ["ALLOWED_USERS"].split(",")}
TARGET_LANG = "ru"
SOURCE_LANG = "auto"
MAX_CHUNK = 4500
MIN_TRANSLATABLE = 2  # skip strings shorter than N chars
PROGRESS_EVERY_N = 2  # update progress every N chapters


def chunk_text(text: str, limit: int = MAX_CHUNK) -> list[str]:
    if len(text) <= limit:
        return [text]
    chunks, current = [], ""
    for sentence in text.replace("\n", " ").split(". "):
        sentence = sentence.strip()
        if not sentence:
            continue
        candidate = (current + ". " + sentence).strip(". ") if current else sentence
        if len(candidate) > limit:
            if current:
                chunks.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def translate_text(text: str, translator: GoogleTranslator, retries: int = 2) -> str:
    text = text.strip()
    if len(text) < MIN_TRANSLATABLE:
        return text
    for attempt in range(retries + 1):
        try:
            chunks = chunk_text(text)
            translated = [translator.translate(c) or c for c in chunks]
            return " ".join(translated)
        except Exception as e:
            if attempt < retries:
                log.warning(f"Translate retry {attempt+1}: {e}")
                continue
            log.warning(f"Translation failed, keeping original: {e}")
            return text


# block-level elements that should be translated as whole units
BLOCK_TAGS = {
    "p", "h1", "h2", "h3", "h4", "h5", "h6",
    "li", "blockquote", "div", "td", "th", "caption", "figcaption",
}


def translate_html_content(html_bytes: bytes, translator: GoogleTranslator) -> bytes:
    """Translate visible text per block element, preserving epub structure."""
    try:
        html = html_bytes.decode("utf-8")
    except UnicodeDecodeError:
        html = html_bytes.decode("utf-8", errors="ignore")

    # strip xml declaration so html.parser doesn't treat it as text
    if html.lstrip().startswith("<?xml"):
        end = html.find("?>")
        if end != -1:
            html = html[end + 2:]

    soup = BeautifulSoup(html, "html.parser")

    # translate <title> separately
    if soup.title and soup.title.string:
        original = soup.title.string.strip()
        if original:
            translated = translate_text(original, translator)
            soup.title.string.replace_with(NavigableString(translated))

    # translate block-level elements as whole units (preserves spacing,
    # loses inline formatting like <em>/<strong> inside, but that's acceptable)
    for tag in soup.find_all(BLOCK_TAGS):
        # skip blocks that contain other block-level children
        if tag.find(BLOCK_TAGS):
            continue
        text = tag.get_text(separator=" ", strip=True)
        if not text or len(text) < MIN_TRANSLATABLE:
            continue
        translated = translate_text(text, translator)
        if translated and translated != text:
            tag.clear()
            tag.append(NavigableString(translated))

    return str(soup).encode("utf-8")


async def translate_epub(src: Path, dst: Path, progress_cb) -> None:
    book = epub.read_epub(str(src))
    translator = GoogleTranslator(source=SOURCE_LANG, target=TARGET_LANG)

    items = [it for it in book.get_items() if it.get_type() == ITEM_DOCUMENT]
    total = len(items)
    log.info(f"epub has {total} document items")

    for idx, item in enumerate(items, 1):
        original = item.get_content()
        try:
            translated = await asyncio.to_thread(
                translate_html_content, original, translator
            )
            item.set_content(translated)
        except Exception as e:
            log.warning(f"Item {item.get_name()} failed: {e}")
        if idx % PROGRESS_EVERY_N == 0 or idx == total:
            await progress_cb(idx, total)

    # translate metadata title
    try:
        titles = book.get_metadata("DC", "title")
        if titles:
            original_title = titles[0][0]
            translated_title = await asyncio.to_thread(
                translator.translate, original_title
            )
            if translated_title:
                book.set_title(f"{translated_title} ({original_title})")
    except Exception as e:
        log.warning(f"Title translation failed: {e}")

    epub.write_epub(str(dst), book)


def is_allowed(update: Update) -> bool:
    user = update.effective_user
    return user is not None and user.id in ALLOWED_USERS


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return
    await update.message.reply_text(
        "Привет! Пришли мне .epub файл — переведу его на русский и верну.\n"
        "Использую Google Translate (бесплатно, без лимитов).\n\n"
        "Большие книги переводятся 5–20 минут — потерпите."
    )


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        return
    await update.message.reply_text(
        "Команды:\n"
        "/start — приветствие\n"
        "/help — эта справка\n\n"
        "Просто пришли .epub файл — получишь переведённую версию."
    )


async def handle_document(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update):
        log.info(f"Rejected user {update.effective_user.id}")
        return

    doc = update.message.document
    if not doc.file_name.lower().endswith(".epub"):
        await update.message.reply_text("Принимаю только .epub файлы.")
        return

    if doc.file_size > 50 * 1024 * 1024:
        await update.message.reply_text("Файл слишком большой (лимит 50 МБ).")
        return

    status = await update.message.reply_text("📥 Скачиваю файл...")

    with tempfile.TemporaryDirectory() as tmp:
        src_path = Path(tmp) / doc.file_name
        dst_name = doc.file_name.rsplit(".", 1)[0] + "_ru.epub"
        dst_path = Path(tmp) / dst_name

        tg_file = await doc.get_file()
        await tg_file.download_to_drive(src_path)

        await status.edit_text("🔄 Перевожу... (это может занять 5–20 минут)")

        async def progress(done: int, total: int) -> None:
            pct = int(done / total * 100) if total else 0
            try:
                await status.edit_text(f"🔄 Перевожу... {pct}% ({done}/{total} глав)")
            except Exception:
                pass

        async def keep_typing():
            while True:
                try:
                    await update.message.chat.send_action(ChatAction.UPLOAD_DOCUMENT)
                except Exception:
                    pass
                await asyncio.sleep(4)

        typing_task = asyncio.create_task(keep_typing())
        try:
            await translate_epub(src_path, dst_path, progress)
        except Exception as e:
            log.exception("Translation failed")
            await status.edit_text(f"❌ Ошибка перевода: {e}")
            return
        finally:
            typing_task.cancel()

        await status.edit_text("📤 Отправляю результат...")
        with open(dst_path, "rb") as f:
            await update.message.reply_document(document=f, filename=dst_name)
        await status.delete()


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    log.info(f"Starting bot for users: {ALLOWED_USERS}")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
