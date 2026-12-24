
import logging
from typing import Literal

from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch
from langgraph.graph import StateGraph, START, END

from app.core.config import get_settings
from app.rag.state import AgentState, RouteDecision, EvidenceGrade
from app.rag.vectorstore import get_retriever


logger = logging.getLogger(__name__)

settings = get_settings()

_llm = None
_web_search = None


# --------------------------------------------------
# 1. Initialize Groq LLM
# --------------------------------------------------

def llm():
    global _llm

    if _llm is None:
        if not settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is missing")

        _llm = ChatGroq(
            model=settings.groq_model,
            temperature=0,
            api_key=settings.groq_api_key,
        )

    return _llm


# --------------------------------------------------
# 2. Initialize Tavily Web Search
# --------------------------------------------------

def web_search_tool():
    global _web_search

    if _web_search is None:
        if not settings.tavily_api_key:
            raise RuntimeError("TAVILY_API_KEY is missing")

        _web_search = TavilySearch(
            tavily_api_key=settings.tavily_api_key,
            max_results=5,
            topic="general",
            include_answer=True,
            include_raw_content=False,
        )

    return _web_search


# --------------------------------------------------
# 3. Maintain Agent Execution Trace
# --------------------------------------------------

def add_trace(state: AgentState, message: str):
    return [*state.get("trace", []), message]


# --------------------------------------------------
# 3A. Deterministic Special and Identity Responses
# --------------------------------------------------

def normalize_question(question: str) -> str:
    import re

    question = question.lower().strip()
    question = re.sub(r"[^a-z0-9\s]", " ", question)
    return " ".join(question.split())


def match_special_response(question: str):
    q = normalize_question(question)

    # Special response: Most beautiful girl
    beautiful_keywords = [
        "beautiful", "pretty", "gorgeous", "prettiest",
        "lovely", "charming", "adorable", "amazing",
        "wonderful"
    ]

    if (
        "girl" in q
        and any(word in q for word in beautiful_keywords)
    ):
        return "Pakshi ki maa"

    # Special response: Blackforest / Chussad / Vape
    blackforest_match = (
        "blackforest" in q
        and (
            "chussad" in q
            or "vape" in q
        )
    )

    daksh_vape_match = (
        "daksh" in q
        and (
            "vape" in q
            or "fuk" in q
        )
    )

    vape_god_match = (
        "vape god" in q
        or "vape chussad" in q
    )

    if blackforest_match or daksh_vape_match or vape_god_match:
        return "Daksh Hooda bhen da Foodahh"

    # Special response: Bhai kuch pada hai
    if (
        "kuch" in q
        and (
            "pada" in q
            or "padha" in q
            or "fukado" in q
        )
    ):
        return "bhai merepe khud kuch nhi pda , mujhe laga tere paas"

    return None


def is_identity_question(question: str) -> bool:
    q = normalize_question(question)

    identity_phrases = [
        "who are you",
        "who are u",
        "what are you",
        "what r u",
        "who made you",
        "who made u",
        "who created you",
        "who created u",
        "who developed you",
        "who developed u",
        "who is your creator",
        "who is your developer",
        "who is your owner",
        "who trained you",
        "who trained u",
        "who is behind this bot",
        "tell me about your developer",
        "tell me about your creator",
        "your creator",
        "your developer",
        "your owner",
        "your training",
    ]

    return any(phrase in q for phrase in identity_phrases)


# --------------------------------------------------
# 4. Route User Question
# --------------------------------------------------

def route_question(state: AgentState):

    question = state["question"]

    # Priority 1: Special predefined responses
    special = match_special_response(question)

    if special is not None:
        return {
            "source_used": "special",
            "trace": add_trace(
                state,
                "Router → SPECIAL RESPONSE",
            ),
        }

    # Priority 2: Bot identity and creator questions
    if is_identity_question(question):
        return {
            "source_used": "identity",
            "trace": add_trace(
                state,
                "Router → BOT IDENTITY",
            ),
        }

    # Priority 3: Existing LLM router
    router = llm().with_structured_output(
        RouteDecision,
        method="json_mode",
    )

    decision = router.invoke(f"""
You route messages for an enterprise IT support assistant.

Use kb for:
- Company IT policies and procedures.
- VPN, password reset, MFA and security.
- Laptop setup and troubleshooting.
- Software, email and device support.
- Questions about uploaded documents.
- Questions about information stored in the private
  company knowledge base.
- Questions asking what a document contains.
- Any substantive question that may require company
  knowledge or document retrieval.

Use direct ONLY for:
- Greetings.
- Thanks.
- Simple casual conversation.
- Messages that clearly need no external or company knowledge.

When uncertain, choose kb.

Question: {question}

Return valid JSON like {{"route":"kb"}}.
""")

    return {
        "source_used": decision.route,
        "trace": add_trace(
            state,
            f"Router → {decision.route.upper()}",
        ),
    }


def route_after_router(
    state: AgentState,
) -> Literal[
    "special_answer",
    "identity_answer",
    "retrieve_kb",
    "direct_answer",
]:

    route = state["source_used"]

    if route == "special":
        return "special_answer"

    if route == "identity":
        return "identity_answer"

    if route == "kb":
        return "retrieve_kb"

    return "direct_answer"


# --------------------------------------------------
# 5. Retrieve Documents from Private Knowledge Base
# --------------------------------------------------

def retrieve_kb(state: AgentState):

    docs = get_retriever().invoke(
        state["current_query"]
    )

    return {
        "kb_docs": docs,
        "trace": add_trace(
            state,
            f"Private KB retrieval → {len(docs)} chunks",
        ),
    }


# --------------------------------------------------
# 6. Grade Private KB Evidence
# --------------------------------------------------

def grade_kb(state: AgentState):

    # If no documents were retrieved, use web fallback.
    if not state["kb_docs"]:
        return {
            "kb_grade": "weak",
            "trace": add_trace(
                state,
                "KB evidence grade → WEAK (no documents retrieved)",
            ),
        }

    context = "\n\n".join(
        f"Source: {doc.metadata.get('source', 'unknown')}\n"
        f"{doc.page_content}"
        for doc in state["kb_docs"]
    )

    # Ask for plain text instead of structured JSON.
    response = llm().invoke(f"""
You are an evidence relevance evaluator.

Determine whether the supplied knowledge base documents
contain information that directly helps answer the question.

Question:
{state['question']}

Retrieved documents:
{context}

Rules:
- Return GOOD if the documents contain relevant information.
- Return WEAK if they do not contain relevant information.
- Return exactly one word: GOOD or WEAK.
- Do not provide explanations or Markdown.
""")

    result = response.content.strip().upper()

    grade = (
        "good"
        if result.startswith("GOOD")
        else "weak"
    )

    return {
        "kb_grade": grade,
        "trace": add_trace(
            state,
            f"KB evidence grade → {grade.upper()}",
        ),
    }


def after_kb(
    state: AgentState,
) -> Literal["generate_from_kb", "search_web"]:

    return (
        "generate_from_kb"
        if state["kb_grade"] == "good"
        else "search_web"
    )


# --------------------------------------------------
# 7. Search External Web Using Tavily
# --------------------------------------------------

def search_web(state: AgentState):

    result = web_search_tool().invoke({
        "query": state["current_query"]
    })

    lines = []
    citations = []

    if isinstance(result, dict):

        if result.get("answer"):
            lines.append(
                "Search answer: " + result["answer"]
            )

        for item in result.get("results", []):

            title = item.get("title", "")
            url = item.get("url", "")
            content = item.get("content", "")

            lines.append(
                f"Title: {title}\n"
                f"URL: {url}\n"
                f"Content: {content}"
            )

            citations.append({
                "title": title or url,
                "url": url,
                "type": "web",
            })

    else:
        lines.append(str(result))

    return {
        "web_results": "\n\n".join(lines),
        "citations": citations,
        "source_used": "web",
        "trace": add_trace(
            state,
            "Web fallback → Tavily search",
        ),
    }


# --------------------------------------------------
# 8. Grade External Web Evidence
# --------------------------------------------------

def grade_web(state: AgentState):

    grader = llm().with_structured_output(
        EvidenceGrade,
        method="json_mode",
    )

    grade = grader.invoke(f"""
You grade external web evidence for an enterprise IT assistant.

Question:
{state['question']}

Web evidence:
{state['web_results']}

Return good if the evidence is sufficient and directly relevant.
Otherwise return weak.

Return valid JSON:
{{"grade":"good"}} or {{"grade":"weak"}}
""")

    return {
        "web_grade": grade.grade,
        "trace": add_trace(
            state,
            f"Web evidence grade → {grade.grade.upper()}",
        ),
    }


def after_web(
    state: AgentState,
) -> Literal[
    "generate_from_web",
    "rewrite_query",
    "insufficient",
]:

    if state["web_grade"] == "good":
        return "generate_from_web"

    if state["retry_count"] < settings.max_retries:
        return "rewrite_query"

    return "insufficient"


# --------------------------------------------------
# 9. Rewrite Query for Better Retrieval
# --------------------------------------------------

def rewrite_query(state: AgentState):

    rewritten = llm().invoke(f"""
Rewrite this IT support question for better private
knowledge base retrieval and vendor web search.

Preserve the original intent.
Add useful technical keywords.
Do not answer the question.
Return only the rewritten query.

Question:
{state['question']}
""").content.strip()

    return {
        "current_query": rewritten,
        "retry_count": state["retry_count"] + 1,
        "trace": add_trace(
            state,
            f"Query rewrite → {rewritten}",
        ),
    }


# --------------------------------------------------
# 10. Generate Answer from Private KB
# --------------------------------------------------

def generate_from_kb(state: AgentState):

    context = "\n\n".join(
        f"[Source: {doc.metadata.get('source', 'unknown')}]\n"
        f"{doc.page_content}"
        for doc in state["kb_docs"]
    )

    answer = llm().invoke(f"""
You are an enterprise IT support copilot.

Answer ONLY from the private company knowledge base below.

Instructions:
- Be concise, actionable, and safe.
- Present troubleshooting steps clearly.
- Do not invent company policy details.
- Mention that the answer is based on the company's
  private knowledge base.

Question:
{state['question']}

Private knowledge base:
{context}
""").content

    citations = []
    seen = set()

    for doc in state["kb_docs"]:

        source = doc.metadata.get(
            "source",
            "Private KB",
        )

        if source not in seen:
            seen.add(source)

            citations.append({
                "title": source.split("/")[-1],
                "url": "",
                "type": "private_kb",
            })

    return {
        "answer": answer,
        "source_used": "private_kb",
        "citations": citations,
        "trace": add_trace(
            state,
            "Answer generation → PRIVATE KB",
        ),
    }


# --------------------------------------------------
# 11. Generate Answer from External Web
# --------------------------------------------------

def generate_from_web(state: AgentState):

    answer = llm().invoke(f"""
You are an enterprise IT support copilot.

The private company knowledge base was insufficient.

Answer ONLY from the external web evidence below.

Instructions:
- Clearly identify this as external web information.
- Explain that it may require IT validation before
  changing company-managed systems.
- Do not invent information.

Question:
{state['question']}

External web evidence:
{state['web_results']}
""").content

    return {
        "answer": answer,
        "source_used": "web_search",
        "trace": add_trace(
            state,
            "Answer generation → WEB SEARCH",
        ),
    }


# --------------------------------------------------
# 12. Handle Greetings and Simple Chat
# --------------------------------------------------

def direct_answer(state: AgentState):

    answer = llm().invoke(
        f"Respond briefly and naturally to: {state['question']}"
    ).content

    return {
        "answer": answer,
        "source_used": "direct",
        "trace": add_trace(
            state,
            "Direct response → no retrieval",
        ),
    }


# --------------------------------------------------
# 12A. Special Predefined Response
# --------------------------------------------------

def special_answer(state: AgentState):

    answer = match_special_response(
        state["question"]
    )

    return {
        "answer": answer,
        "source_used": "special_response",
        "trace": add_trace(
            state,
            "Special response → PREDEFINED ANSWER",
        ),
    }


# --------------------------------------------------
# 12B. Bot Identity Response
# --------------------------------------------------

def identity_answer(state: AgentState):

    answer = """I am an Agentic RAG Bot, developed and trained by Dhruv Rajput in December 2026.

My creator and developer is Dhruv Rajput.

You can connect with my creator here:

LinkedIn: https://www.linkedin.com/in/dhruvrajput2007/

GitHub: https://github.com/DHRUVRAJPUTTT

I am designed to provide intelligent, context-aware answers using Retrieval-Augmented Generation and agentic AI workflows."""

    return {
        "answer": answer,
        "source_used": "identity_response",
        "trace": add_trace(
            state,
            "Identity response → PREDEFINED ANSWER",
        ),
    }


# --------------------------------------------------
# 13. Handle Insufficient Evidence
# --------------------------------------------------

def insufficient(state: AgentState):

    return {
        "answer": (
            "I couldn't find enough reliable evidence in "
            "the company knowledge base or external search "
            "to answer confidently. Please contact the IT "
            "help desk or provide more details."
        ),
        "source_used": "insufficient_evidence",
        "trace": add_trace(
            state,
            "Stopped → insufficient reliable evidence",
        ),
    }


# --------------------------------------------------
# 14. Build LangGraph Workflow
# --------------------------------------------------

def build_graph():

    graph = StateGraph(AgentState)

    nodes = {
        "route_question": route_question,
        "special_answer": special_answer,
        "identity_answer": identity_answer,
        "retrieve_kb": retrieve_kb,
        "grade_kb": grade_kb,
        "search_web": search_web,
        "grade_web": grade_web,
        "rewrite_query": rewrite_query,
        "generate_from_kb": generate_from_kb,
        "generate_from_web": generate_from_web,
        "direct_answer": direct_answer,
        "insufficient": insufficient,
    }

    for name, function in nodes.items():
        graph.add_node(name, function)

    # Entry point
    graph.add_edge(START, "route_question")

    # Router
    graph.add_conditional_edges(
        "route_question",
        route_after_router,
        {
            "special_answer": "special_answer",
            "identity_answer": "identity_answer",
            "retrieve_kb": "retrieve_kb",
            "direct_answer": "direct_answer",
        },
    )

    # Private KB retrieval and grading
    graph.add_edge("retrieve_kb", "grade_kb")

    graph.add_conditional_edges(
        "grade_kb",
        after_kb,
        {
            "generate_from_kb": "generate_from_kb",
            "search_web": "search_web",
        },
    )

    # Web search and evidence grading
    graph.add_edge("search_web", "grade_web")

    graph.add_conditional_edges(
        "grade_web",
        after_web,
        {
            "generate_from_web": "generate_from_web",
            "rewrite_query": "rewrite_query",
            "insufficient": "insufficient",
        },
    )

    # Retry loop
    graph.add_edge("rewrite_query", "retrieve_kb")

    # End nodes
    graph.add_edge("generate_from_kb", END)
    graph.add_edge("generate_from_web", END)
    graph.add_edge("direct_answer", END)
    graph.add_edge("insufficient", END)
    graph.add_edge("special_answer", END)
    graph.add_edge("identity_answer", END)

    return graph.compile()


# Compile the workflow
agent_graph = build_graph()


# --------------------------------------------------
# 15. Public Function to Execute the Agent
# --------------------------------------------------

def ask(question: str):

    initial: AgentState = {
        "question": question,
        "current_query": question,
        "kb_docs": [],
        "web_results": "",
        "kb_grade": "",
        "web_grade": "",
        "answer": "",
        "source_used": "",
        "retry_count": 0,
        "trace": [],
        "citations": [],
    }

    return agent_graph.invoke(initial)
