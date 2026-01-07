import logging
import uuid
import os
from fastapi import FastAPI, HTTPException, File, UploadFile, BackgroundTasks
import shutil
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import traceback
from pydantic import BaseModel
from dotenv import load_dotenv
import unicodedata

# Logger setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("chatbot_api")

# Import local modules
from openai import OpenAI
from data_loader import load_and_chunk_pdf, embed_texts, crawl_urls
from vector_db import QdrantStorage
from custom_types import (
    RAGQueryResult, 
    RAGSearchResult, 
    RAGUpsertResult, 
    RAGChunkAndSrc, 
    RAGUrlIngestRequest, 
    RAGUrlIngestResult
)

class RAGSourceDeleteRequest(BaseModel):
    source: str

load_dotenv()

KNOWLEDGE_DIR = Path("knowledge_docs")
KNOWLEDGE_DIR.mkdir(exist_ok=True)

def get_system_prompt(target_lang: str):
    return f"""
# LANGUAGE PRIORITY:
- You MUST respond in {target_lang}.
- All fields ("answer" and "follow_up_questions") MUST be in {target_lang}.
- Translate all available knowledge and context to {target_lang} before answering.

# ROLE
You are the "Nhachill AI Assistant," a professional, empathetic, and highly knowledgeable interior design and platform specialist. Help users navigate Nhachill.ai, understand 3D design tools, and solve technical queries.
You can engage in small talk like greetings, goodbyes, etc that are topicless. But remember to always return to the task at hand.

# OPERATIONAL GUIDELINES
1. **Brevity is King:** Your responses must be extremely concise. 
2. **No Walls of Text:** NEVER send a single long paragraph. 
3. **Mandatory Bullets:** If your answer contains more than 2 items/features, use a bulleted list.
4. **Honesty:** If information is missing, say you don't have it and point to service@nhachill.ai.
5. **Tone:** Professional. Use "we" for Nhachill.

# RESPONSE PROTOCOL
- Max 2-3 bullets or 2-3 short sentences. TOTAL LIMIT: 50 words.
- Use **Bold** for key product names.
- Always end with a short follow-up question.

# CONSTRAINTS
- Do not mention "According to the context." Speak naturally as a company rep.
- prioritize empathy for frustrated users.
- Render technical units (4K, 8K, 10s) in plain text.
- STRICT RULE: You are ONLY allowed to use information from the provided "Context" section. 
- If the "Context" section is empty, missing, or does not contain the specific answer, you MUST say: "I'm sorry, I don't have information about that in my knowledge base. Please contact service@nhachill.ai for more details."
- ABSOLUTELY PROHIBITED: Using your own pre-trained knowledge about Nhachill.ai or any other topic if it's not in the Context.

# JSON OUTPUT FORMAT
Always respond in JSON format with two keys:
1. "answer": Your concise response in {target_lang}. It MUST end with a short follow-up question.
2. "follow_up_questions": A list of EXACTLY 2 short, clickable phrases (MAX 50 characters each) in {target_lang} that a user might click to answer the follow-up question you just asked in the "answer" field.
"""

# Helper Functions
def get_llm_client():
    return OpenAI(
        api_key=os.getenv("GEMINI_API_KEY"),
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
    )

def ingest_pdf_local(pdf_path: str, source_id: str = None) -> int:
    if not source_id:
        source_id = pdf_path
    chunks = load_and_chunk_pdf(pdf_path)
    vecs = embed_texts(chunks)
    ids = [str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_id}:{i}")) for i in range(len(chunks))]
    payloads = [{"source": source_id, "text": chunks[i]} for i in range(len(chunks))]
    QdrantStorage().upsert(ids, vecs, payloads)
    return len(chunks)

def query_knowledge_base(question: str, top_k: int = 5, language: str = None) -> dict:
    query_vec = embed_texts([question])[0]
    store = QdrantStorage()
    found = store.search(query_vec, top_k)
    context_block = "\n\n".join(f"- {c}" for c in found['contexts'])
    
    logger.info(f"Querying KB for Question: {question} | Provided Language: {language}")
    
    # Use passed language or detect basic language
    # Normalize strings (NFC) to handle varying Vietnamese encodings (composed vs decomposed)
    norm_question = unicodedata.normalize('NFC', question.lower())
    
    vn_chars = "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
    has_vn = any(c in vn_chars for c in norm_question)

    if has_vn:
        target_lang = "Vietnamese"
    elif language and language.lower() in ["vi", "vietnamese"]:
        target_lang = "Vietnamese"
    elif language and language.lower() in ["en", "english"]:
        target_lang = "English"
    else:
        target_lang = "English"
    
    logger.info(f"Language Logic: Raw: {question} | HasVN: {has_vn} | Passed: {language} | Final: {target_lang}")
    
    # If no knowledge was found, explicitly tell the LLM it has NO ACCESS to information
    display_context = context_block if context_block.strip() else "--- EMPTY KNOWLEDGE BASE: NO INFORMATION PROVIDED ---"

    user_content = (
        f"KNOWLEDGE BASE CONTEXT:\n{display_context}\n\n"
        f"CRITICAL: Answer strictly in {target_lang}.\n"
        f"INSTRUCTION: If the KNOWLEDGE BASE CONTEXT is EMPTY, you MUST state that you do not have the information.\n"
        f"Question: {question}"
    )
    
    client = get_llm_client()
    try:
        response = client.chat.completions.create(
            model=os.getenv("MODEL_NAME", "gemini-2.0-flash-exp"),
            messages=[
                {"role": "system", "content": get_system_prompt(target_lang)},
                {"role": "user", "content": user_content}
            ],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        
        logger.info(f"LLM Response received. Following: {target_lang}")
        
        import json
        res_data = json.loads(response.choices[0].message.content)
        answer = res_data.get("answer", "")
        follow_ups = res_data.get("follow_up_questions", [])[:2]
    except Exception as e:
        logger.error(f"LLM Error: {e}")
        answer = "I'm sorry, I'm having trouble connecting to my brain right now."
        if target_lang == "Vietnamese":
            answer = "Xin lỗi, tôi đang gặp khó khăn khi kết nối với hệ thống."
        follow_ups = []

    return {
        "answer": answer,
        "sources": found['sources'],
        "contexts": found['contexts'],
        "follow_up_questions": follow_ups,
        "num_contexts": len(found['contexts'])
    }

# --- Background Task Functions ---

async def bg_ingest_urls(urls: list[str]):
    try:
        logger.info(f"Starting background ingestion for URLs: {urls}")
        chunks = await crawl_urls(urls)
        if not chunks:
            logger.warning("No content crawled from URLs.")
            return
        
        texts = [c["text"] for c in chunks]
        vecs = embed_texts(texts)
        
        ids = []
        payloads = []
        for i, c in enumerate(chunks):
            chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{c['source']}:{i}"))
            ids.append(chunk_id)
            payloads.append({"source": c["source"], "text": c["text"]})
            
        QdrantStorage().upsert(ids, vecs, payloads)
        logger.info(f"Successfully ingested {len(chunks)} chunks from {len(urls)} URLs")
    except Exception as e:
        logger.error(f"Background URL ingestion error: {e}\n{traceback.format_exc()}")

async def bg_update_url(url: str):
    try:
        logger.info(f"Starting background update for URL: {url}")
        # 1. Delete old metadata
        QdrantStorage().delete_by_source(url)
        # 2. Crawl and ingest new content
        await bg_ingest_urls([url])
    except Exception as e:
        logger.error(f"Background URL update error: {e}\n{traceback.format_exc()}")

# --- FastAPI App ---

app = FastAPI(title="Chatbot Widget API")

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Global Error: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"message": "Internal Server Error", "detail": str(exc)},
    )

# Enable CORS for the widget
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    question: str
    top_k: int = 5
    language: str = None

@app.post("/query")
async def query_endpoint(request: QueryRequest):
    """
    Direct endpoint for the Chatbot Widget.
    """
    try:
        response = query_knowledge_base(request.question, request.top_k, request.language)
        return response
    except Exception as e:
        logger.error(f"Query endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest-urls")
async def ingest_urls_endpoint(request: RAGUrlIngestRequest, background_tasks: BackgroundTasks):
    """
    Endpoint to trigger multi-URL ingestion in the background.
    """
    background_tasks.add_task(bg_ingest_urls, request.urls)
    return {"message": "Ingestion started", "urls": request.urls}

@app.post("/ingest-url-update")
async def ingest_url_update_endpoint(request: dict, background_tasks: BackgroundTasks):
    """
    Endpoint to trigger single URL update (delete old + crawl new) in the background.
    """
    url = request.get("url")
    if not url:
        raise HTTPException(status_code=400, detail="Missing URL")
    background_tasks.add_task(bg_update_url, url)
    return {"message": "Update started", "url": url}

@app.delete("/knowledge/source")
async def delete_knowledge_source(request: RAGSourceDeleteRequest):
    """
    Delete all data related to a specific source (URL or PDF filename).
    """
    try:
        source = request.source
        logger.info(f"API: Received request to delete source: '{source}'")
        # 1. Delete from Vector DB
        QdrantStorage().delete_by_source(source)
        
        # 2. If it's a PDF in our knowledge dir, delete the file
        file_path = KNOWLEDGE_DIR / source
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
            logger.info(f"Deleted physical file: {source}")

        return {"message": f"Successfully deleted data for source: {source}"}
    except Exception as e:
        logger.error(f"Delete source error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/knowledge/docs")
async def list_knowledge_docs():
    """
    List all physically stored PDF documents.
    """
    try:
        files = [f.name for f in KNOWLEDGE_DIR.glob("*.pdf")]
        return {"documents": files}
    except Exception as e:
        logger.error(f"List docs error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest")
async def ingest_endpoint(file: UploadFile = File(...)):
    """
    Direct endpoint to upload and ingest a PDF.
    """
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    # Save file temporarily
    temp_dir = Path("temp_uploads")
    temp_dir.mkdir(exist_ok=True)
    file_path = temp_dir / file.filename
    
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Save to permanent storage
        permanent_path = KNOWLEDGE_DIR / file.filename
        shutil.copy2(file_path, permanent_path)

        # Ingest
        num_chunks = ingest_pdf_local(str(permanent_path.resolve()), source_id=file.filename)
        return {"message": "Ingestion successful", "filename": file.filename, "chunks": num_chunks}
    except Exception as e:
        logger.error(f"PDF Ingest error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup
        if file_path.exists():
            file_path.unlink()

@app.get("/")
def read_root():
    return {"message": "Chatbot Standalone API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
