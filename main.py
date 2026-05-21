import os, pickle, time, threading, urllib.request, urllib.parse, json
import board, busio
import adafruit_dht
import adafruit_ads1x15.ads1115 as ADS
from adafruit_ads1x15.analog_in import AnalogIn
import pandas as pd
from datetime import datetime
from collections import deque

from sms_alert import broadcast_reading, send_email_alert, reply_to_user, \
                      add_subscriber, remove_subscriber, _telegram_send
from config import SENSOR_READ_INTERVAL, TELEGRAM_BOT_TOKEN

# ── Sensor setup ──────────────────────────────────────────────────────────
_dht    = adafruit_dht.DHT11(board.D4)          # DHT11 on GPIO4
_i2c    = busio.I2C(board.SCL, board.SDA)
_ads    = ADS.ADS1115(_i2c)                      # ADS1115 via I2C
_mq135  = AnalogIn(_ads, ADS.P0)                 # MQ135 on ADS1115 A0

MODEL_PATH   = os.path.join(os.path.dirname(__file__), 'models', 'air_quality_model.pkl')
model        = pickle.load(open(MODEL_PATH, 'rb'))
LABELS       = {0: 'Good', 1: 'Moderate', 2: 'Poor'}
FEATURES     = ['Temperature', 'Humidity', 'MQ135_Voltage', 'MQ135_Value']

_latest      = {}
_lock        = threading.Lock()
_history     = deque(maxlen=20)
_poor_streak = 0
POOR_THRESHOLD = 2


def read_sensors():
    """Read real sensor data from DHT11 and MQ135 via ADS1115."""
    temp     = _dht.temperature
    humidity = _dht.humidity
    voltage  = round(_mq135.voltage, 3)
    raw      = _mq135.value
    if temp is None or humidity is None:
        raise ValueError("DHT11 returned None — retrying next cycle")
    return round(temp, 1), round(humidity, 1), voltage, raw


# ── Bot command handlers ──────────────────────────────────────────────────

def _cmd_history():
    with _lock:
        rows = list(_history)
    if not rows:
        return "📭 No readings yet."
    icons = {'Good': '🟢', 'Moderate': '🟡', 'Poor': '🔴'}
    lines = ["🕒 <b>Last 5 Readings</b>\n"]
    for r in list(reversed(rows))[:5]:
        icon = icons.get(r['quality'], '⚪')
        lines.append(f"{icon} {r['timestamp']}\n"
                     f"   Quality: {r['quality']}  |  Voltage: {r['voltage']}V\n"
                     f"   Temp: {r['temperature']}°C  |  Humidity: {r['humidity']}%\n")
    return '\n'.join(lines)


def _cmd_stats():
    with _lock:
        rows = list(_history)
    if not rows:
        return "📭 No data yet."
    temps  = [r['temperature'] for r in rows]
    hums   = [r['humidity']    for r in rows]
    volts  = [r['voltage']     for r in rows]
    counts = {'Good': 0, 'Moderate': 0, 'Poor': 0}
    for r in rows:
        counts[r['quality']] += 1
    total = len(rows)
    return (
        f"📊 <b>Statistics (last {total} readings)</b>\n\n"
        f"🌡 Temperature\n"
        f"   Avg: {round(sum(temps)/total, 1)}°C  |  Min: {min(temps)}  |  Max: {max(temps)}\n\n"
        f"💧 Humidity\n"
        f"   Avg: {round(sum(hums)/total, 1)}%  |  Min: {min(hums)}  |  Max: {max(hums)}\n\n"
        f"⚡ Gas Voltage\n"
        f"   Avg: {round(sum(volts)/total, 3)}V  |  Min: {min(volts)}  |  Max: {max(volts)}\n\n"
        f"🎯 Predictions\n"
        f"   🟢 Good     : {counts['Good']} ({round(counts['Good']/total*100)}%)\n"
        f"   🟡 Moderate : {counts['Moderate']} ({round(counts['Moderate']/total*100)}%)\n"
        f"   🔴 Poor     : {counts['Poor']} ({round(counts['Poor']/total*100)}%)"
    )


def _cmd_graph():
    with _lock:
        rows = list(_history)
    if not rows:
        return "📭 No data yet."
    icons = {'Good': '🟢', 'Moderate': '🟡', 'Poor': '🔴'}
    lines = ["📈 <b>Voltage Trend (last 10 readings)</b>\n"]
    for r in rows[-10:]:
        bar  = '█' * int(r['voltage'] / 3.3 * 15)
        icon = icons.get(r['quality'], '⚪')
        lines.append(f"{icon} {r['voltage']:.2f}V |{bar}")
    return '\n'.join(lines)


# ── Bot listener ──────────────────────────────────────────────────────────
def _bot_listener():
    offset = None
    url    = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"

    while True:
        try:
            params = {'timeout': 30, 'allowed_updates': ['message']}
            if offset:
                params['offset'] = offset
            data   = urllib.parse.urlencode(params).encode()
            result = json.loads(urllib.request.urlopen(
                urllib.request.Request(url, data=data), timeout=35
            ).read())

            for update in result.get('result', []):
                offset  = update['update_id'] + 1
                message = update.get('message', {})
                text    = message.get('text', '').lower().strip()
                chat_id = message.get('chat', {}).get('id')

                if not chat_id:
                    continue

                if text in ['/start', '/help']:
                    _telegram_send(chat_id,
                        "🌿 <b>Air Quality Monitor Bot</b>\n\n"
                        "Commands:\n"
                        "/status      — latest reading\n"
                        "/subscribe   — receive every reading automatically\n"
                        "/unsubscribe — stop receiving readings\n"
                        "/history     — last 5 readings\n"
                        "/stats       — averages and quality counts\n"
                        "/graph       — voltage bar chart")

                elif text == '/subscribe':
                    add_subscriber(chat_id)
                    _telegram_send(chat_id,
                        "✅ <b>Subscribed!</b>\n"
                        "You will now receive every air quality reading.\n"
                        "Send /unsubscribe to stop.")

                elif text == '/unsubscribe':
                    remove_subscriber(chat_id)
                    _telegram_send(chat_id,
                        "🔕 <b>Unsubscribed.</b>\n"
                        "You will no longer receive readings.")

                elif text in ['/status', 'hi', 'hello']:
                    with _lock:
                        latest = dict(_latest)
                    if latest:
                        reply_to_user(chat_id, latest['temperature'], latest['humidity'],
                                      latest['voltage'], latest['quality'], latest['timestamp'])
                    else:
                        _telegram_send(chat_id, "⏳ No reading yet, please wait a moment.")

                elif text == '/history':
                    _telegram_send(chat_id, _cmd_history())

                elif text == '/stats':
                    _telegram_send(chat_id, _cmd_stats())

                elif text == '/graph':
                    _telegram_send(chat_id, _cmd_graph())

        except Exception as e:
            print(f"  [BOT] Listener error: {e}")
            time.sleep(5)


# ── Main loop ─────────────────────────────────────────────────────────────
def main():
    global _poor_streak

    print("=" * 45)
    print("  Air Quality Monitor — IoT")
    print(f"  Email  : after {POOR_THRESHOLD} consecutive Poor readings")
    print("  Telegram: every reading broadcast")
    print("  Bot    : /status /subscribe /history /stats /graph")
    print(f"  Loop   : every {SENSOR_READ_INTERVAL} seconds")
    print("=" * 45 + "\n")

    threading.Thread(target=_bot_listener, daemon=True).start()

    while True:
        try:
            temp, humidity, voltage, raw = read_sensors()
            features  = pd.DataFrame([[temp, humidity, voltage, raw]], columns=FEATURES)
            quality   = LABELS[model.predict(features)[0]]
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            if quality == 'Poor':
                _poor_streak += 1
            else:
                _poor_streak = 0

            print(f"[{timestamp}]  Temp={temp}C  Hum={humidity}%  V={voltage:.3f}V  -> {quality}  (streak: {_poor_streak})")

            broadcast_reading(temp, humidity, voltage, quality, timestamp)

            if _poor_streak == POOR_THRESHOLD:
                print(f"  {POOR_THRESHOLD} consecutive Poor — sending email...")
                send_email_alert(temp, humidity, voltage, timestamp, _poor_streak)

            reading = {'temperature': temp, 'humidity': humidity,
                       'voltage': voltage, 'quality': quality, 'timestamp': timestamp}
            with _lock:
                _latest.update(reading)
                _history.append(reading)

        except Exception as e:
            print(f"  [SENSOR] Error: {e}")

        time.sleep(SENSOR_READ_INTERVAL)


if __name__ == '__main__':
    main()
