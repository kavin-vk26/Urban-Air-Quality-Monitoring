# 🌿 Air Quality Monitoring System
### IoT + Machine Learning + Email Alerts + Telegram Bot

---

## Overview

A real-time air quality monitoring system that reads sensor data, classifies air quality using a Machine Learning model, and sends alerts via **Email** and **Telegram**.

- Predicts air quality as **Good**, **Moderate**, or **Poor**
- Broadcasts every reading to Telegram
- Sends email alert only after **2 consecutive Poor** readings
- Telegram bot responds to any user's commands in real time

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

## Hardware (for real deployment)

| Component | Purpose |
|---|---|
| Arduino Uno | Microcontroller |
| MQ135 Gas Sensor | Measures air/gas concentration (voltage output) |
| DHT11 Sensor | Measures temperature and humidity |
| ADS1115 ADC | Converts MQ135 analog voltage to digital |

**Wiring:**
- DHT11 DATA → Arduino Digital Pin 4
- MQ135 OUT → ADS1115 A0
- ADS1115 → Arduino via I2C (SDA, SCL)

> Currently uses **simulated sensor data**. To use real sensors, replace `read_sensors()` in `main.py` with the commented-out Arduino serial read block.

---

## How It Works

```
Sensors (MQ135 + DHT11)
    → Arduino (sends CSV over USB Serial)
        → Python reads: Temp, Humidity, Voltage, Raw ADC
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

> Temperature and humidity are included as features but **voltage is the primary deciding factor** — so the model won't misclassify based on room temperature alone.

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/air-quality-monitor.git
cd air-quality-monitor
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure credentials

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

### 4. Generate dataset and train model

```bash
python generate_dataset.py
python train_model.py
```

### 5. Run

```bash
python main.py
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

Anyone can use the bot by searching your bot's username on Telegram and sending `/start`.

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
  Air Quality Monitor — Final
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

**Email (after 2 consecutive Poor):**
```
Subject: ⚠️ Air Quality Alert — POOR (2 consecutive readings)

AIR QUALITY ALERT
===================================
Status     : POOR (for 2 consecutive readings)
Time       : 2024-01-01 10:30:10
Temperature: 37.5 °C
Humidity   : 84.3 %
Gas Voltage: 2.891 V
===================================
Action     : Ventilate the area immediately!
```

---

## Dependencies

```
scikit-learn
numpy
pandas
```

Email and Telegram use Python built-in libraries (`smtplib`, `urllib`) — no extra packages needed.

---

## License

MIT License
