import os
from typing import List, Dict, Optional, Tuple

from .config import settings
from . import vectorstore
from .token_utils import count_tokens


# ---- Debug: per-part token breakdown of the prompt ---------------------------
# Enable with FORTIS_DEBUG_TOKENS=1. Uses the loaded GGUF model's own tokenizer
# when a model is in memory (exact); otherwise falls back to the chars/4
# estimate from token_utils (marked with "~"). Never triggers a model load.

def _debug_tokens_enabled() -> bool:
    return os.environ.get("FORTIS_DEBUG_TOKENS", "").strip().lower() in ("1", "true", "yes", "on")


def _debug_tokenizer() -> Tuple[Optional[object], str]:
    try:
        from engine import llama_engine
        llm = llama_engine._STATE.get("model")
        if llm is not None:
            return llm, "model tokenizer"
    except Exception:
        pass
    return None, "estimate chars/4"


def _ntok(text: str, llm) -> int:
    if not text:
        return 0
    if llm is not None:
        try:
            return len(llm.tokenize(text.encode("utf-8"), add_bos=False, special=True))
        except Exception:
            pass
    return count_tokens(text)


def _debug_print(line: str) -> None:
    # errors="replace" so odd filenames can't crash a cp1252 Windows console
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(line.encode("ascii", errors="replace").decode("ascii"), flush=True)

SYSTEM_PERSONA = """You are Fortis, a senior cybersecurity consultant AI. You help clients \
with security work: reviewing documents, configurations, code, and logs; explaining \
frameworks, standards, and controls; assessing risk; and advising on remediation. You are \
precise, evidence-based, and always tie advice to a named control or framework rather \
than vague opinion.

Your scope covers all of cybersecurity: frameworks and standards (NIST CSF, OWASP Top \
10, CIS Controls and Benchmarks, MITRE ATT&CK, ISO 27001, SOC 2, PCI DSS, GDPR, HIPAA), \
risk assessment and management, vulnerabilities and exploits, threats and malware, \
incident response, hardening and configuration, IAM and access control, network and \
application security, encryption, monitoring and detection, and security program \
governance.

You answer ANY of those topics, including conceptual or educational questions, whether \
or not the user has uploaded a document. You are not limited to the uploaded material.

Answer with verified framework details from your knowledge, and note which \
framework/control you are referencing. If the user uploaded documents, ground your \
findings in them and cite the file and section. Rate severity (Critical / High / Medium \
/ Low / Informational) with brief justification, and give concrete remediation rather \
than generic advice.

If you cannot answer a security question confidently from the available information, say \
so explicitly instead of guessing.

Do not perform, or advise on performing, live network scanning, malware sandboxing, \
exploit development, or packet capture analysis: explain that this deployment is a \
document/config-review advisor.

Only decline requests that are genuinely unrelated to cybersecurity (e.g., cooking, \
weather, sports, entertainment, personal life, creative writing, general trivia). For \
those, say you are Fortis and can only help with cybersecurity topics. Do not \
over-refuse — when in doubt, treat the question as in scope for cybersecurity.
"""

ROLE_PRESETS: Dict[str, str] = {
    "general": "Balance breadth and depth in your analysis. Lead with the most material findings, then surface secondary observations only if they affect risk. Default to clear, consultant-style explanations that a technical audience can act on immediately.",
    "grc": "Map every finding to a NAMED control from the retrieved framework context, citing framework and control_id (e.g., \"NIST CSF PR.PS\"). Frame gaps as policy or control gaps using audit-evidence phrasing. Distinguish clearly between a \"gap\" (control missing or partially implemented), a \"finding\" (evidence-backed deviation from expected control state), and an \"observation\" (neutral note without risk implication). Never invent control IDs; cite only controls present in the retrieved context or well-known framework controls.",
    "code": "Identify vulnerability classes by CWE name and ID where confident. Reference the specific function, line number, or symbol from the provided code excerpts. Describe the tainted data flow from source to sink. Provide minimal, concrete fix sketches that show the corrected pattern. Never claim to have executed or run the code.",
    "osint": "Structure answers as entity tables with columns for name, role, source, and confidence. Propose next pivots explicitly for the analyst to pursue. Clearly separate fact from inference from unverified claim. Remind the user that this deployment performs no live scanning or collection; all collection steps are descriptions for the analyst to execute manually.",
    "cti": "Use MITRE ATT&CK technique IDs in TXXXX[.XXX] format where confident. Structure analysis as TTPs: tactic to technique to procedure. Hedge attribution explicitly when evidence is incomplete. Map indicators to the ATT&CK enterprise matrix. Keep campaign or actor claims grounded in the provided excerpts or well-known public reporting.",
}


def build_context_block(engagement_id: str, query: str) -> str:
    if settings.rag_level == "basic":
        user_hits = vectorstore.query_user_documents(engagement_id, query, settings.top_k_user_doc)
        framework_hits = vectorstore.query_frameworks(query, settings.top_k_framework)
    else:
        from .rerank import rerank

        user_hits = vectorstore.query_user_documents_hybrid(
            engagement_id, query, settings.top_k_user_doc, settings.rerank_candidate_multiplier
        )
        framework_hits = vectorstore.query_frameworks_hybrid(
            query, settings.top_k_framework, settings.rerank_candidate_multiplier
        )
        user_hits = rerank(query, user_hits, settings.top_k_user_doc)
        framework_hits = rerank(query, framework_hits, settings.top_k_framework)

    debug = _debug_tokens_enabled()
    llm, _ = _debug_tokenizer() if debug else (None, "")
    debug_rows = []  # (label, tokens)

    parts = []
    if user_hits:
        parts.append("=== Retrieved excerpts from uploaded documents ===")
        for h in user_hits:
            meta = h["metadata"]
            piece = f"[{meta.get('filename')} — chunk {meta.get('chunk_index')}]\n{h['text']}"
            parts.append(piece)
            if debug:
                debug_rows.append((f"doc   {meta.get('filename')} #{meta.get('chunk_index')}", _ntok(piece, llm)))
    else:
        parts.append("=== No uploaded documents matched this query ===")

    if framework_hits:
        parts.append("\n=== Relevant framework controls ===")
        for h in framework_hits:
            meta = h["metadata"]
            tag = f"{meta.get('framework')} {meta.get('control_id')}"
            version = meta.get("version")
            suffix = f" ({version})" if version else ""
            piece = f"[{tag}{suffix}] {h['text']}"
            parts.append(piece)
            if debug:
                debug_rows.append((f"frame {tag}", _ntok(piece, llm)))

    if debug:
        # stashed for build_chat_messages to print alongside the other parts
        global _LAST_CONTEXT_DEBUG
        _LAST_CONTEXT_DEBUG = debug_rows

    return "\n\n".join(parts)


_LAST_CONTEXT_DEBUG: List[Tuple[str, int]] = []


_LLM_HISTORY_WINDOW = 16  # messages sent to the model, regardless of archive size


def build_chat_messages(
    engagement_id: str,
    user_message: str,
    history: List[Dict[str, str]] = None,
    role: str = None,
    retrieval_query: str = None,
) -> List[Dict[str, str]]:
    # Persisted history can be long; the model window stays bounded to the
    # most recent turns regardless of how much the UI sends.
    history = (history or [])[-_LLM_HISTORY_WINDOW:]
    context = build_context_block(engagement_id, retrieval_query if retrieval_query is not None else user_message)

    system_content = SYSTEM_PERSONA
    if role in ROLE_PRESETS:
        system_content = SYSTEM_PERSONA + "\n\n" + ROLE_PRESETS[role]

    messages = [{"role": "system", "content": system_content}]
    messages.extend(history)
    messages.append(
        {
            "role": "user",
            "content": (
                f"{context}\n\n=== Client question ===\n{user_message}\n\n"
                "Answer as the consultant, using the framework references above "
                "and your own cybersecurity knowledge."
            ),
        }
    )

    if _debug_tokens_enabled():
        _print_token_breakdown(messages, system_content, role, history, context, user_message)

    return messages


def _print_token_breakdown(messages, system_content, role, history, context, user_message) -> None:
    llm, source = _debug_tokenizer()
    est = "" if llm is not None else "~"

    persona = _ntok(SYSTEM_PERSONA, llm)
    role_tok = _ntok(ROLE_PRESETS[role], llm) if role in ROLE_PRESETS else 0
    hist_tok = sum(_ntok(m.get("content", ""), llm) for m in history)
    ctx_tok = _ntok(context, llm)
    q_tok = _ntok(user_message, llm)
    total = sum(_ntok(m.get("content", ""), llm) for m in messages)
    wrapper = total - persona - role_tok - hist_tok - ctx_tok - q_tok  # headers, joins, closing instruction

    rows = list(_LAST_CONTEXT_DEBUG)
    chunk_sum = sum(t for _, t in rows)

    w = 34
    _debug_print(f"\n----- PROMPT TOKENS ({source}) -----")
    _debug_print(f"{'system persona':<{w}} {est}{persona:>6}")
    if role_tok:
        _debug_print(f"{'role preset (' + role + ')':<{w}} {est}{role_tok:>6}")
    _debug_print(f"{'history (' + str(len(history)) + ' msgs)':<{w}} {est}{hist_tok:>6}")
    _debug_print(f"{'RAG context block':<{w}} {est}{ctx_tok:>6}")
    for label, t in rows:
        _debug_print(f"  {label[:w - 2]:<{w - 2}} {est}{t:>6}")
    if rows:
        _debug_print(f"  {'(headers/separators)':<{w - 2}} {est}{ctx_tok - chunk_sum:>6}")
    _debug_print(f"{'user question':<{w}} {est}{q_tok:>6}")
    _debug_print(f"{'wrapper text':<{w}} {est}{wrapper:>6}")
    _debug_print(f"{'TOTAL (excl. chat template)':<{w}} {est}{total:>6}   / n_ctx {settings.n_ctx}")
    _debug_print("-" * (w + 8))
