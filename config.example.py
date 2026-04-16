# ── Email Config ──────────────────────────────────────────────────────────
# Enable or disable email alerts
EMAIL_ENABLED     = True

# Gmail address you are sending FROM
EMAIL_FROM        = "your_email@gmail.com"

# Gmail App Password (NOT your Gmail login password)
# How to get it: Google Account → Security → 2-Step Verification → App Passwords
EMAIL_PASSWORD    = "your_16_char_app_password"

# List of recipient email addresses
EMAIL_TO          = ["recipient1@gmail.com", "recipient2@gmail.com"]

EMAIL_SMTP_SERVER = "smtp.gmail.com"
EMAIL_SMTP_PORT   = 587

# ── Telegram Config ───────────────────────────────────────────────────────
# Enable or disable Telegram alerts
TELEGRAM_ENABLED   = True

# Bot token from @BotFather on Telegram
TELEGRAM_BOT_TOKEN = "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz"

# Your chat ID from @userinfobot on Telegram
# Can be a list for multiple recipients
TELEGRAM_CHAT_ID   = ["your_chat_id"]

# ── Settings ──────────────────────────────────────────────────────────────
# Seconds between each sensor reading
SENSOR_READ_INTERVAL   = 5

# Minimum gap between emails to avoid spam (seconds)
ALERT_COOLDOWN_SECONDS = 300
