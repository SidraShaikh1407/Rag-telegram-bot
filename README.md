# Telegram RAG Bot

A Telegram bot that accepts PDF, DOCX, PPTX, and image uploads, extracts text, builds a local FAISS vector store, and answers questions based on the uploaded content.

## Features

- Upload documents or images to Telegram
- Extracts text from PDFs, PowerPoint files, Word documents, and images using OCR
- Builds embeddings with `sentence-transformers/all-MiniLM-L6-v2`
- Uses a local vector store (`FAISS`) for similarity search
- Sends questions to an Ollama model for answer generation

## Requirements

- Python 3.11+ recommended
- Telegram bot token
- Ollama runtime installed and accessible
- Tesseract OCR installed at `C:\Program Files\Tesseract-OCR\tesseract.exe`

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Create a `.env` file in the project root with:

```env
BOT_TOKEN=your_telegram_bot_token
```

3. Ensure Tesseract is installed and the path in `bot.py` is correct.

4. Start the bot:

```bash
python bot.py
```

## Usage

- Send `/start` to the bot
- Upload a supported document or photo
- Ask a question in the chat after the document is processed

## Notes

- Uploaded files are saved to `uploads/`
- Extracted text is processed per user session
- The bot currently uses `ollama.chat` with `model="llama3"`

## Files

- `bot.py` - Telegram bot implementation
- `requirements.txt` - Python dependencies
- `.gitignore` - ignores local artifacts and uploads
