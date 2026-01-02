from google import genai
from google.genai import types
from llama_index.readers.file import PDFReader
from llama_index.core.node_parser import SentenceSplitter
from dotenv import load_dotenv
import os
import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key)
except Exception as e:
    print(f"Failed to initialize GenAI client: {e}")
    client = None

EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 3072

splitter = SentenceSplitter(chunk_size=1000, chunk_overlap=200)

def load_and_chunk_pdf(path: str):
    docs = PDFReader().load_data(file=path)
    texts = [d.text for d in docs if getattr(d, 'text', None)]
    chunks = []
    for t in texts:
        chunks.extend(splitter.split_text(t))
    return chunks

async def crawl_urls(urls: list[str]) -> list[dict]:
    """
    Crawls multiple URLs and returns a list of chunks with source metadata.
    Each element in the list is a dict: {"text": chunk_text, "source": url}
    """
    browser_config = BrowserConfig(headless=True)
    run_config = CrawlerRunConfig(cache_mode=CacheMode.BYPASS)

    all_chunks = []
    async with AsyncWebCrawler(config=browser_config) as crawler:
        results = await crawler.arun_many(urls=urls, config=run_config)
        for result in results:
            if result.success:
                url = result.url
                markdown = result.markdown
                chunks = splitter.split_text(markdown)
                for chunk in chunks:
                    all_chunks.append({"text": chunk, "source": url})
            else:
                print(f"Failed to crawl {result.url}: {result.error_message}")
                
    return all_chunks

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not client:
        raise ValueError("Google GenAI client is not initialized. Please set GEMINI_API_KEY.")
    
    # Gemini API limit: 100 items per batch
    BATCH_SIZE = 100
    all_embeddings = []
    
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i:i + BATCH_SIZE]
        try:
            response = client.models.embed_content(
                model=EMBED_MODEL,
                contents=batch,
                config=types.EmbedContentConfig(output_dimensionality=EMBED_DIM)
            )
            # Ensure we extract values from each embedding object
            batch_embeddings = [item.values for item in response.embeddings]
            all_embeddings.extend(batch_embeddings)
        except Exception as e:
            print(f"Error embedding batch {i // BATCH_SIZE}: {e}")
            raise e
            
    return all_embeddings
