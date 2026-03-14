# Temp Mail Scraper (Flask + Selenium)

A Python/Flask service for automating interaction with a temporary email provider at `https://tempail.com/ua/`.

## Features

- Get current temporary email address
- List incoming emails
- Read full email content
- Refresh (regenerate) the temporary email address

All responses are returned as JSON.

## Requirements

- Python 3.10+
- Google Chrome or Chromium installed

## Setup & Run

### 1. Clone / unpack the project
```bash
cd Unilime
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

ChromeDriver is downloaded automatically via `webdriver-manager` on first run.

### 4. Start the server
```bash
python main.py
```

Server runs at `http://127.0.0.1:5000` by default.

### 5. Docker (optional)
```bash
docker compose build
docker compose up
```

## API Reference

All responses follow this structure:
```json
{
  "status": "ok" | "error",
  "data": { ... },
  "error": "error message (only if status=error)"
}
```

### GET /api/email
Returns the current temporary email address.
```bash
curl http://127.0.0.1:5000/api/email
```
```json
{
  "status": "ok",
  "data": { "email": "[email]" }
}
```

---

### GET /api/inbox
Returns a list of received emails.
```bash
curl http://127.0.0.1:5000/api/inbox
```
```json
{
  "status": "ok",
  "data": [
    {
      "id": "0",
      "sender": "Example Sender",
      "subject": "Test message",
      "time": "1 min ago"
    }
  ]
}
```

Returns an empty list `[]` if inbox is empty.

---

### GET /api/email/\<id\>
Returns full content of an email by its id.
```bash
curl http://127.0.0.1:5000/api/email/0
```
```json
{
  "status": "ok",
  "data": {
    "id": "0",
    "sender": "Example Sender",
    "subject": "Test message",
    "time": "1 min ago",
    "body": "Email body text..."
  }
}
```

---

### POST /api/email/refresh
Generates a new temporary email address.
```bash
curl -X POST http://127.0.0.1:5000/api/email/refresh
```
```json
{
  "status": "ok",
  "data": { "email": "[email protected]" }
}
```

## Error Handling & Logging

- Errors return `status: "error"` with HTTP `500`, or `400` for invalid input (e.g. bad email id).
- Log level is controlled via `LOG_LEVEL` env variable (`DEBUG`, `INFO`, `WARNING`). Default: `INFO`.

## Notes

- The app maintains a single browser instance (singleton) shared across all requests.
- Selectors in `tempmail_client.py` may need updating if `tempail.com` changes its markup.