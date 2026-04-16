import time
import smtplib
import urllib.request
import urllib.parse
import json
from email.mime.text import MIMEText
from config import (
    EMAIL_ENABLED, EMAIL_FROM, EMAIL_PASSWORD, EMAIL_TO,
    EMAIL_SMTP_SERVER, EMAIL_SMTP_PORT,
    TELEGRAM_ENABLED, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID,
    ALERT_COOLDOWN_SECONDS
)

_last_email_sent = 0
_subscribers     = set()


def _telegram_send(chat_id, message):
    url    = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data   = urllib.parse.urlencode({'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML'}).encode()
    result = json.loads(urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=10).read())
    return result.get('ok', False)


def _format_reading(temperature, humidity, voltage, quality, timestamp):
    """Clean reading format — no action line, just the data."""
    icons = {'Good': '🟢', 'Moderate': '🟡', 'Poor': '🔴'}
    icon  = icons.get(quality, '⚪')
    return (
        f"{icon} <b>Air Quality: {quality}</b>\n"
        f"🕐 {timestamp}\n"
        f"🌡 Temp     : {temperature} °C\n"
        f"💧 Humidity : {humidity} %\n"
        f"⚡ Voltage  : {voltage} V"
    )


def add_subscriber(chat_id):
    _subscribers.add(str(chat_id))


def remove_subscriber(chat_id):
    _subscribers.discard(str(chat_id))


def broadcast_reading(temperature, humidity, voltage, quality, timestamp):
    """Broadcast every reading to all configured + subscribed chat IDs."""
    if not TELEGRAM_ENABLED:
        return
    message  = _format_reading(temperature, humidity, voltage, quality, timestamp)
    chat_ids = set(TELEGRAM_CHAT_ID if isinstance(TELEGRAM_CHAT_ID, list) else [TELEGRAM_CHAT_ID])
    chat_ids.update(_subscribers)
    for chat_id in chat_ids:
        try:
            _telegram_send(chat_id, message)
            print(f"  [TELEGRAM] Sent to {chat_id}")
        except Exception as e:
            print(f"  [TELEGRAM] Failed for {chat_id}: {e}")


def send_email_alert(temperature, humidity, voltage, timestamp, streak):
    """Send email alert after consecutive Poor readings, with cooldown."""
    global _last_email_sent

    if not EMAIL_ENABLED:
        return False

    now = time.time()
    if now - _last_email_sent < ALERT_COOLDOWN_SECONDS:
        remaining = int(ALERT_COOLDOWN_SECONDS - (now - _last_email_sent))
        print(f"  [EMAIL] Cooldown active — {remaining}s remaining, skipping.")
        return False

    try:
        recipients = EMAIL_TO if isinstance(EMAIL_TO, list) else [EMAIL_TO]
        body = (
            f"AIR QUALITY ALERT\n"
            f"{'=' * 35}\n"
            f"Status     : POOR (for {streak} consecutive readings)\n"
            f"Time       : {timestamp}\n"
            f"Temperature: {temperature} °C\n"
            f"Humidity   : {humidity} %\n"
            f"Gas Voltage: {voltage} V\n"
            f"{'=' * 35}\n"
            f"Action     : Ventilate the area immediately!"
        )
        msg            = MIMEText(body)
        msg['Subject'] = f"⚠️ Air Quality Alert — POOR ({streak} consecutive readings)"
        msg['From']    = EMAIL_FROM
        msg['To']      = ', '.join(recipients)
        with smtplib.SMTP(EMAIL_SMTP_SERVER, EMAIL_SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_FROM, EMAIL_PASSWORD)
            server.sendmail(EMAIL_FROM, recipients, msg.as_string())
        _last_email_sent = now
        print(f"  [EMAIL] Alert sent to {recipients}")
        return True
    except Exception as e:
        print(f"  [EMAIL] Failed: {e}")
        return False


def reply_to_user(chat_id, temperature, humidity, voltage, quality, timestamp):
    """Reply to a user with the latest reading."""
    try:
        _telegram_send(chat_id, _format_reading(temperature, humidity, voltage, quality, timestamp))
    except Exception as e:
        print(f"  [TELEGRAM] Reply failed: {e}")
