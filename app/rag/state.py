# Defining Agent State and Workflow as did in the Notebook(.ipynb) file !
# app/rag/state.py: Defines the data structures shared between LangGraph nodes.


from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langchain_core.documents import Document


class RouteDecision(BaseModel):
    route: Literal["kb", "direct"] = Field(
        description="kb for IT/support questions; direct for greetings or simple chat"
    )


class EvidenceGrade(BaseModel):
    grade: Literal["good", "weak"] = Field(
        description="Whether the available evidence is sufficient to answer"
    )


class AgentState(TypedDict):
    question: str
    current_query: str
    kb_docs: list[Document]
    web_results: str
    kb_grade: str
    web_grade: str
    answer: str
    source_used: str
    retry_count: int
    trace: list[str]
    citations: list[dict]

#   classes     |     Purpose
# RouteDecision |	Decides whether a question needs KB retrieval or a direct response.
# EvidenceGrade |	Determines whether retrieved evidence is sufficient.
# AgentState    |	Holds all information passed between LangGraph nodes.
