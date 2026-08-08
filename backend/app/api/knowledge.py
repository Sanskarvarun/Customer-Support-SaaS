from fastapi import APIRouter, Depends

from app.rag.retriever import get_retriever
from app.services.auth_service import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/search")
async def search_knowledge(
    query: str,
    current_user: User = Depends(get_current_user),
):
    """Search the knowledge base — authenticated endpoint."""
    retriever = get_retriever()
    results = retriever.search(query)
    citations = retriever.to_citations(results)
    return {"query": query, "results": citations}


@router.get("/status")
async def knowledge_status(
    current_user: User = Depends(get_current_user),
):
    """Check if knowledge base is populated."""
    from app.rag.vector_store import get_vector_store
    store = get_vector_store()
    count = store.count()
    return {"chunks": count, "populated": count > 0}
