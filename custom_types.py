import pydantic

class RAGChunkAndSrc(pydantic.BaseModel):
    chunks: list[str]
    source_id: str | None = None

class RAGUpsertResult(pydantic.BaseModel):
    ingested: int

class RAGSearchResult(pydantic.BaseModel):
    contexts: list[str]
    sources: list[str]

class RAGQueryResult(pydantic.BaseModel):
    answer: str
    sources: list[str]
    num_contexts: int
    follow_up_questions: list[str] = []

class RAGUrlIngestRequest(pydantic.BaseModel):
    urls: list[str]

class RAGUrlIngestResult(pydantic.BaseModel):
    ingested_chunks: int
    urls_processed: int
