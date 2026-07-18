"""
核心 __init__.py
"""
from app.core.embedding import get_embedding
from app.core.vector_store import vector_store
from app.core.document_parser import parse_document, chunk_text
from app.core.prompt_templates import build_rag_prompt, format_references_for_response
from app.core.streaming import StreamingService
