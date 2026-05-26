import os
from dotenv import load_dotenv
import ollama

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings

from pypdf import PdfReader
from pptx import Presentation
from docx import Document
from PIL import Image

from PIL import Image
import pytesseract

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
# ======================
# LOAD ENV
# ======================

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

# ======================
# CREATE UPLOAD FOLDER
# ======================

os.makedirs("uploads", exist_ok=True)

# ======================
# MEMORY
# ======================

user_docs = {}

# ======================
# START COMMAND
# ======================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Upload PDF, DOCX, PPTX, or images and ask questions."
    )

# ======================
# PDF TEXT
# ======================

def extract_pdf(path):
    text = ""

    reader = PdfReader(path)

    for page in reader.pages:
        content = page.extract_text()

        if content:
            text += content + "\n"

    return text

# ======================
# PPT TEXT
# ======================

def extract_ppt(path):
    text = ""

    prs = Presentation(path)

    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text += shape.text + "\n"

    return text

# ======================
# DOCX TEXT
# ======================

def extract_docx(path):
    doc = Document(path)

    text = ""

    for para in doc.paragraphs:
        text += para.text + "\n"

    return text

# ======================
# IMAGE OCR
# ======================

def extract_image(path):
    image = Image.open(path)

    text = pytesseract.image_to_string(image)

    return text

# ======================
# VECTOR STORE
# ======================

def create_vectorstore(text):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )

    chunks = splitter.split_text(text)

    embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

    vectorstore = FAISS.from_texts(
        chunks,
        embeddings
    )

    return vectorstore

# ======================
# PROCESS TEXT
# ======================

async def process_text(update, text):
    if not text.strip():
        await update.message.reply_text(
            "Could not extract text."
        )
        return

    vectorstore = create_vectorstore(text)

    user_docs[update.effective_user.id] = vectorstore

    await update.message.reply_text(
        "Document processed successfully. Ask questions now."
    )

# ======================
# HANDLE DOCUMENTS
# ======================

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        doc = update.message.document

        file_name = doc.file_name.lower()

        file = await doc.get_file()

        save_path = f"uploads/{file_name}"

        await file.download_to_drive(save_path)

        await update.message.reply_text(
            "Processing document..."
        )

        text = ""

        if file_name.endswith(".pdf"):
            text = extract_pdf(save_path)

        elif file_name.endswith(".pptx"):
            text = extract_ppt(save_path)

        elif file_name.endswith(".docx"):
            text = extract_docx(save_path)

        elif (
            file_name.endswith(".jpg")
            or file_name.endswith(".jpeg")
            or file_name.endswith(".png")
        ):
            text = extract_image(save_path)

        else:
            await update.message.reply_text(
                "Unsupported file format."
            )
            return

        await process_text(update, text)

    except Exception as e:
        await update.message.reply_text(
            f"Error processing document: {e}"
        )

# ======================
# HANDLE NORMAL TELEGRAM PHOTOS
# ======================

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        photo = update.message.photo[-1]

        file = await photo.get_file()

        save_path = "uploads/photo.jpg"

        await file.download_to_drive(save_path)

        await update.message.reply_text(
            "Processing image..."
        )

        text = extract_image(save_path)

        await process_text(update, text)

    except Exception as e:
        await update.message.reply_text(
            f"Error processing image: {e}"
        )

# ======================
# QUESTION ANSWERING
# ======================

async def answer_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id

        if user_id not in user_docs:
            await update.message.reply_text(
                "Upload a document first."
            )
            return

        question = update.message.text

        vectorstore = user_docs[user_id]

        docs = vectorstore.similarity_search(question)

        context_text = "\n".join(
            [doc.page_content for doc in docs]
        )

        prompt = f"""
Answer the question based on the context below.

Context:
{context_text}

Question:
{question}
"""

        

        response = ollama.chat(
    model="llama3",
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)

        answer = response["message"]["content"]

        await update.message.reply_text(answer)

    except Exception as e:
        await update.message.reply_text(
            f"Error generating answer: {e}"
        )

# ======================
# APP
# ======================

app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(
    CommandHandler("start", start)
)

app.add_handler(
    MessageHandler(
        filters.Document.ALL,
        handle_document
    )
)

app.add_handler(
    MessageHandler(
        filters.PHOTO,
        handle_photo
    )
)

app.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        answer_question
    )
)

print("Bot running...")

app.run_polling()