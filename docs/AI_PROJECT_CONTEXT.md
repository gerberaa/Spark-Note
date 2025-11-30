# AI Project Context & Documentation

## 🤖 Instructions for AI Agents
This document serves as the **Single Source of Truth** for the "Telegram Notebook" project.
- **Analyze this file** before making any changes to understand the project structure and rules.
- **Update this file** if you add new features, change file structures, or modify the data schema.
- **Respect the rules** defined in the "Development Rules" section.

---

## 1. Project Overview
**Name:** Telegram Записник (Sui Notebook)
**Purpose:** A personal notebook application accessible via a Telegram Bot and a Telegram Mini App (Web App).
**Core Functionality:** Create, Read, Update, Delete (CRUD) notes.
**Data Storage:** Hybrid.
- **Primary (Fast):** JSON file (`data/notes.json`).
- **Backup/Sync:** Telegram Channel (messages represent notes).

### Tech Stack
- **Backend:** Python 3.8+, FastAPI, `python-telegram-bot` (v20.7).
- **Frontend:** HTML5, CSS3, Vanilla JavaScript.
- **Database:** Flat JSON file (`data/notes.json`) + Telegram Channel.

---

## 2. File Structure & Responsibilities

```text
sui/
├── backend/
│   ├── main.py             # [CRITICAL] Entry point. Runs FastAPI + Telegram Bot.
│   ├── bot.py              # [LOGIC] Telegram Bot command handlers.
│   ├── storage.py          # [DATA] JSON file operations.
│   ├── telegram_service.py # [SYNC] Logic to sync notes to Telegram Channel.
│   ├── requirements.txt    # [CONFIG] Python dependencies.
│   └── .env                # [CONFIG] Secrets (BOT_TOKEN, CHANNEL_ID).
├── frontend/
│   ├── index.html          # [FRONTEND] Main entry point for the Mini App.
│   ├── style.css           # [FRONTEND] Styles.
│   └── script.js           # [FRONTEND] Logic (UI, API calls).
├── data/
│   └── notes.json          # [DATA] The database. Stores all notes.
├── docs/
│   ├── AI_PROJECT_CONTEXT.md   # [DOCS] This file.
│   ├── README.md               # [DOCS] General user documentation.
│   └── MINI_APP_README.md      # [DOCS] Mini App documentation.
└── scripts/
    └── show-auth.js            # [TOOL] Puppeteer script for testing.
```

---

## 3. Architecture & Data Flow

### Unified Backend (`backend/main.py`)
The project now uses a single Python process (FastAPI) that manages both the Web API and the Telegram Bot.
- **Run:** `python backend/main.py` (or `uvicorn backend.main:app`).
- **API:** Serves REST endpoints for the frontend.
- **Bot:** Runs in the background (polling) within the same event loop.

### Data Storage (`data/notes.json`)
- **Schema:**
  ```json
  {
    "user_id_string": [
      {
        "id": 1716...,            // Timestamp-based ID
        "title": "Note Title",
        "content": "Full note content...",
        "date": "YYYY-MM-DD HH:MM:SS",
        "message_id": 123         // ID of the message in the Telegram Channel
      }
    ]
  }
  ```

### Telegram Channel Sync
- **Create:** Note saved to JSON -> Message sent to Channel -> `message_id` saved to JSON.
- **Update:** Note updated in JSON -> Message edited in Channel.
- **Delete:** Note removed from JSON -> Message deleted from Channel.

### The Mini App (`frontend/`)
- **Served by:** FastAPI at root URL `/`.
- **API Calls:**
  - `GET /api/notes?user_id=...`
  - `POST /api/notes`
  - `PUT /api/notes/{id}`
  - `DELETE /api/notes/{id}`

---

## 4. Development Rules & Standards

### General
1.  **Language:** Code comments and UI text are primarily in **Ukrainian**.
2.  **Environment:** Use `.env` for sensitive data (`BOT_TOKEN`, `CHANNEL_ID`).

### Python (Backend)
1.  **Async/Await:** All I/O operations must be `async`.
2.  **Services:** Keep logic separated: `storage.py` for files, `telegram_service.py` for Telegram API, `bot.py` for user interaction.
3.  **FastAPI:** Use Pydantic models for request validation.

### JavaScript (Frontend)
1.  **User ID:** Always pass `user_id` in API requests (retrieved from `tg.initDataUnsafe`).
2.  **Responsiveness:** UI must work on mobile (<480px) and desktop.

### Critical Constraints
1.  **Channel ID:** Must be configured in `.env` for sync to work.
2.  **Bot Permissions:** Bot must be an Admin in the target Channel to post/edit/delete messages.

---

## 5. Current Status & Known Issues
- **Auth:** Authentication relies on `user_id` passed from frontend (insecure for public web, acceptable for Mini App if validated via `initData` signature - *TODO*).
- **Sync Latency:** Telegram API calls can be slow; UI updates optimistically but waits for server confirmation.

---

## 6. How to Update This Project
1.  **Read this file.**
2.  **Modify Backend:** Edit `backend/*.py`. Restart server to apply.
3.  **Modify Frontend:** Edit `frontend/*.js|css|html`. Refresh browser/Telegram to apply.
4.  **Update Documentation:** Keep this file in sync with changes.
