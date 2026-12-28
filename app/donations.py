"""بلاک حمایت ایزی دان و کپشن فایل‌های تحویلی.

ایزی دان هیچ روش پرداختی ندارد و هیچ آدرس مالی‌ای نمایش نمی‌دهد؛
بلاک حمایت فقط یک خط تشکر است و اگر صاحب ربات با /setprogress
هدفی گذاشته باشد، خط پیشرفت هزینه‌ی سرور هم زیرش می‌آید.
اسپانسرها را صاحب ربات با /addsponsor مدیریت می‌کند و اسپانسر
منقضی‌شده خودش پنهان می‌شود."""
import html, json, re, time
from . import db
from .i18n import t as tr

# ایزی دان روش پرداخت ندارد؛ این لیست عمداً خالی است تا هیچ
# آدرس مالی‌ای در کپشن یا پیام حمایت رندر نشود.
PAYMENT_METHODS = []

CAPTION_LIMIT = 1000  # parsed chars; Telegram's caption cap is 1024

def progress_line(lang):
    """The collective-funding line, or None when no goal is set.
    Read from kv at call time so workers pick up /setprogress
    changes without a restart."""
    try:
        goal = int(db.get_kv("support_goal") or 0)
        raised = int(db.get_kv("support_raised") or 0)
    except (TypeError, ValueError):
        return None
    if goal <= 0:
        return None
    return tr(lang, "support_progress", raised=f"{raised:,}", goal=f"{goal:,}")

def active_sponsors():
    """Unexpired sponsors from kv `sponsors` (JSON list of
    {name, tagline, handle, until}). Owner-managed via /addsponsor;
    read at call time so workers pick changes up without a restart,
    and expired entries hide themselves so a trial cannot overrun."""
    try:
        items = json.loads(db.get_kv("sponsors") or "[]")
    except (TypeError, ValueError):
        return []
    now = time.time()
    return [s for s in items if isinstance(s, dict) and s.get("name")
            and s.get("handle") and float(s.get("until") or 0) > now]

def sponsor_block(lang):
    """Sponsor block (HTML, open blockquote per Reza 2026-12-21):
    header + one entry per sponsor, name — tagline / @handle.
    None when no sponsor is active. Sponsor text is owner-entered
    but still escaped."""
    sponsors = active_sponsors()
    if not sponsors:
        return None
    rows = []
    for s in sponsors:
        head = html.escape(s["name"])
        if s.get("tagline"):
            head += " — " + html.escape(s["tagline"])
        handle = s["handle"]
        if handle.startswith(("http://", "https://")):
            # Sponsor gave a link instead of an @id (2026-12-21):
            # show it as a tappable link.
            rows.append(head + "\n" + f'<a href="{html.escape(handle, quote=True)}">'
                        + html.escape(handle) + "</a>")
        else:
            rows.append(head + "\n" + html.escape(handle))
    return (tr(lang, "sponsor_header") + "\n<blockquote>"
            + "\n\n".join(rows) + "</blockquote>")

def support_block(lang):
    """خط تشکر + خط پیشرفت اختیاری (HTML). هیچ آدرس پرداختی در کار
    نیست؛ متن‌ها از i18n می‌آیند و متن کاربر در آن نیست، پس زیر
    حالت HTML امن است."""
    lines = [tr(lang, "support_block_header")]
    progress = progress_line(lang)
    if progress:
        lines.append(progress)
    return "\n".join(lines)

def _parsed_len(html_text):
    """Length Telegram counts against the caption cap: tags stripped,
    entities unescaped."""
    return len(html.unescape(re.sub(r"<[^>]+>", "", html_text)))

def share_url(token):
    return f"https://t.me/downloaderclbot?start={token}"

def build_caption(title, lang, share_token=None):
    """HTML caption for a delivered file: title, footer, optional
    share-link section, support block. The title is the only
    user-controlled part and is escaped; it is truncated (never the
    footer, share line or block) so the parsed length stays within
    CAPTION_LIMIT."""
    # 2026-12-21 (Reza): no footer line and no share link in the
    # caption — sharing is a green inline button under the file.
    # 2026-12-21 (Reza): donation block removed from the caption so
    # sponsors stand out; /donate and the support button remain.
    tail = sponsor_block(lang) or ""
    title = (title or "").strip()
    if re.fullmatch(r"Video by .+", title):
        title = ""  # X extractor placeholder title, not a real title
    if not title:
        return tail
    if not tail:
        budget = CAPTION_LIMIT
        if len(title) > budget:
            title = title[:budget - 1].rstrip() + "…"
        return html.escape(title)
    budget = CAPTION_LIMIT - _parsed_len(tail) - 2  # blank line after title
    if len(title) > budget:
        title = title[:max(0, budget - 1)].rstrip() + "…"
    return f"{html.escape(title)}\n\n{tail}"


def share_button(lang, token):
    """Green inline share button (Bot API style=success) carrying the
    share link, attached under the delivered file."""
    if not token:
        return None
    # t.me/share/url opens Telegram's native share picker (choose a
    # chat/person) instead of restarting the bot in the same chat.
    import urllib.parse
    link = share_url(token)
    text = tr(lang, "share_text")
    url = ("https://t.me/share/url?url=" + urllib.parse.quote(link, safe="")
           + "&text=" + urllib.parse.quote(text, safe=""))
    return {"inline_keyboard": [[{
        "text": tr(lang, "share_button"),
        "url": url,
        "style": "success",
    }]]}
