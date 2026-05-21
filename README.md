# 🌿 Air Quality Monitoring System
### IoT + Raspberry Pi + Machine Learning + Email Alerts + Telegram Bot

---

## Overview

A real-time air quality monitoring system built on **Raspberry Pi** that reads live sensor data from a **DHT11** (temperature & humidity) and **MQ135** gas sensor (via ADS1115 ADC), classifies air quality using a Machine Learning model, and sends alerts via **Email** and **Telegram**.

- Reads real sensor data from DHT11 and MQ135 via ADS1115
- Predicts air quality as **Good**, **Moderate**, or **Poor**
- Broadcasts every reading to Telegram
- Sends email alert only after **2 consecutive Poor** readings
- Telegram bot responds to commands in real time

---

## Project Structure

```
project_final/
├── main.py                  ← main loop: reads sensors, predicts, triggers alerts
├── sms_alert.py             ← email + telegram alert logic
├── config.py                ← your credentials (not committed to git)
├── config.example.py        ← template — copy this to config.py and fill in
├── generate_dataset.py      ← generates synthetic training data
├── train_model.py           ← trains and saves the ML model
├── requirements.txt         ← Python dependencies
└── models/
    └── air_quality_model.pkl  ← saved trained model (generated locally)
```

---

## Hardware

| Component | Purpose |
|---|---|
| Raspberry Pi 4 | Main controller running Python |
| MQ135 Gas Sensor | Measures air/gas concentration (analog voltage) |
| DHT11 Sensor | Measures temperature and humidity |
| ADS1115 ADC | Converts MQ135 analog voltage to digital (I2C) |

### Wiring

| Sensor | Pin | Raspberry Pi |
|---|---|---|
| DHT11 DATA | → | GPIO 4 (Pin 7) |
| DHT11 VCC  | → | 3.3V (Pin 1) |
| DHT11 GND  | → | GND (Pin 6) |
| ADS1115 VDD | → | 3.3V |
| ADS1115 GND | → | GND |
| ADS1115 SCL | → | GPIO 3 / SCL (Pin 5) |
| ADS1115 SDA | → | GPIO 2 / SDA (Pin 3) |
| MQ135 AOUT  | → | ADS1115 A0 |
| MQ135 VCC   | → | 5V |
| MQ135 GND   | → | GND |

---

## How It Works

```
DHT11 → Temperature + Humidity
MQ135 → ADS1115 (I2C) → Voltage + Raw ADC
    → Raspberry Pi reads all 4 values
        → ML Model predicts: Good / Moderate / Poor
            → Telegram: every reading broadcast
            → Email: only after 2 consecutive Poor readings
```

---

## ML Model

- **Algorithm:** Logistic Regression
- **Features:** Temperature, Humidity, MQ135 Voltage, Raw ADC Value
- **Labels:** Good (voltage < 1.2V) | Moderate (1.2–2.0V) | Poor (> 2.0V)
- **Training data:** 1000 synthetic samples
- **Accuracy:** 100% on synthetic data

---

## Setup

### 1. Enable I2C on Raspberry Pi

```bash
sudo raspi-config
# Interface Options → I2C → Enable
sudo reboot
```

Verify ADS1115 is detected:
```bash
sudo i2cdetect -y 1
# Should show address 0x48
```

### 2. Clone the repository

```bash
git clone https://github.com/yourusername/air-quality-monitor.git
cd air-quality-monitor
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure credentials

```bash
cp config.example.py config.py
```

Open `config.py` and fill in:

```python
EMAIL_FROM        = "your_email@gmail.com"
EMAIL_PASSWORD    = "your_app_password"       # Gmail App Password
EMAIL_TO          = ["recipient@gmail.com"]
TELEGRAM_BOT_TOKEN = "your_bot_token"         # from @BotFather
TELEGRAM_CHAT_ID   = ["your_chat_id"]         # from @userinfobot
```

**Gmail App Password:**
Google Account → Security → 2-Step Verification → App Passwords → Generate

**Telegram Bot:**
1. Message @BotFather → `/newbot` → copy the token
2. Message @userinfobot → `/start` → copy your chat ID
3. Open your bot and send `/start` before running

### 5. Generate dataset and train model

```bash
python generate_dataset.py
python train_model.py
```

### 6. Run

```bash
python main.py
```

To run continuously in the background:
```bash
nohup python main.py &
```

Or set up as a systemd service (see below).

---

## Run as a systemd Service (Auto-start on Boot)

Create `/etc/systemd/system/airquality.service`:

```ini
[Unit]
Description=Air Quality Monitor
After=network.target

[Service]
ExecStart=/usr/bin/python3 /home/pi/air-quality-monitor/main.py
WorkingDirectory=/home/pi/air-quality-monitor
Restart=always
User=pi

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable airquality
sudo systemctl start airquality
sudo systemctl status airquality
```

---

## Telegram Bot Commands

| Command | Description |
|---|---|
| `/start` or `/help` | Show all available commands |
| `/status` | Get the latest reading once |
| `/subscribe` | Receive every reading automatically |
| `/unsubscribe` | Stop receiving readings |
| `/history` | Last 5 readings |
| `/stats` | Averages, min, max, quality counts |
| `/graph` | Voltage bar chart of last 10 readings |

---

## Alert Behavior

| Event | Action |
|---|---|
| Every reading | Sent to Telegram (all subscribers) |
| 2 consecutive Poor readings | Email sent to all recipients |
| Good or Moderate reading | Poor streak resets to 0 |
| Email cooldown (5 min) | No duplicate emails within cooldown period |

---

## Configuration Reference (`config.py`)

| Setting | Default | Description |
|---|---|---|
| `SENSOR_READ_INTERVAL` | `5` | Seconds between readings |
| `ALERT_COOLDOWN_SECONDS` | `300` | Min gap between emails |
| `POOR_THRESHOLD` | `2` | Consecutive Poor count before email (in `main.py`) |

---

## Sample Output

**Terminal:**
```
=============================================
  Air Quality Monitor — IoT
  Email  : after 2 consecutive Poor readings
  Telegram: every reading broadcast
  Bot    : /status /subscribe /history /stats /graph
  Loop   : every 5 seconds
=============================================

[2024-01-01 10:30:00]  Temp=24.1C  Hum=55.3%  V=0.923V  -> Good   (streak: 0)
[2024-01-01 10:30:05]  Temp=36.2C  Hum=82.1%  V=2.654V  -> Poor   (streak: 1)
[2024-01-01 10:30:10]  Temp=37.5C  Hum=84.3%  V=2.891V  -> Poor   (streak: 2)
  2 consecutive Poor — sending email...
  [EMAIL] Alert sent to ['recipient@gmail.com']
  [TELEGRAM] Sent to 925273439
```

**Telegram message (every reading):**
```
🔴 Air Quality: Poor
🕐 2024-01-01 10:30:05
🌡 Temp     : 36.2 °C
💧 Humidity : 82.1 %
⚡ Voltage  : 2.654 V
```

---

## Dependencies

```
scikit-learn
numpy
pandas
adafruit-circuitpython-dht
adafruit-circuitpython-ads1x15
RPi.GPIO
```

Email and Telegram use Python built-in libraries (`smtplib`, `urllib`) — no extra packages needed.

---

## Troubleshooting

| Issue | Fix |
|---|---|
| `Temporary failure in name resolution` | Run `echo "nameserver 8.8.8.8" \| sudo tee /etc/resolv.conf` |
| `DHT11 returned None` | Loose wiring or read too fast — increase `SENSOR_READ_INTERVAL` |
| `ADS1115 not found` | Check I2C is enabled: `sudo i2cdetect -y 1` |
| `No module named board` | Run `pip install adafruit-blinka` |

---

## License

MIT License
