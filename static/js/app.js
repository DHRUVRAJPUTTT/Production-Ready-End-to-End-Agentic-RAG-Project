// ==========================================
// AURELIA — ENTERPRISE IT SUPPORT COPILOT
// Frontend Application Logic
// ==========================================

const API_URL = "/api/chat";
const UPLOAD_URL = "/api/ingest";
const HEALTH_URL = "/api/health";

// Navigation & Chrome
const siteNav = document.getElementById("siteNav");
const navToggle = document.getElementById("navToggle");
const mobileDrawer = document.getElementById("mobileDrawer");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const footerHealth = document.getElementById("footerHealth");
const heroParallax = document.getElementById("heroParallax");

// Chat Studio
const chat = document.getElementById("chat");
const form = document.getElementById("chatForm");
const input = document.getElementById("question");
const charCount = document.getElementById("charCount");
const resetChatBtn = document.getElementById("resetChatBtn");
const examples = document.querySelectorAll(".example");
const sendBtn = form.querySelector('button[type="submit"]');

// Trace Inspector
const tracePanel = document.getElementById("trace");
const traceCount = document.getElementById("traceCount");
const sourceBox = document.getElementById("sourceBox");
const sourceUsed = document.getElementById("sourceUsed");
const rewriteBox = document.getElementById("rewriteBox");
const rewrittenQuery = document.getElementById("rewrittenQuery");

// Upload Modal
const uploadModal = document.getElementById("uploadModal");
const closeUpload = document.getElementById("closeUpload");
const uploadTriggers = [
    document.getElementById("openUpload"),
    document.getElementById("openUploadNav"),
    document.getElementById("openUploadMobile"),
    document.getElementById("openUploadSection"),
].filter(Boolean);
const adminKey = document.getElementById("adminKey");
const toggleKeyVis = document.getElementById("toggleKeyVis");
const fileInput = document.getElementById("fileInput");
const dropzone = document.getElementById("dropzone");
const dropzoneTitle = document.getElementById("dropzoneTitle");
const dropzoneSub = document.getElementById("dropzoneSub");
const uploadBtn = document.getElementById("uploadBtn");
const uploadStatus = document.getElementById("uploadStatus");

let busy = false;
let lastFocusedElement = null;

const SOURCE_LABELS = {
    private_kb: "Private Company Knowledge Base",
    web_search: "External Web Search",
    insufficient_evidence: "Insufficient Evidence",
    direct: "Direct Response",
};

const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// ==========================================
// HELPERS
// ==========================================

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function openInNewTab(link) {
    link.target = "_blank";
    link.rel = "noopener noreferrer";
}

function setBusy(value) {
    busy = value;
    sendBtn.disabled = value;
    input.disabled = value;
    examples.forEach(btn => {
        btn.disabled = value;
    });
}

function resetTrace() {
    tracePanel.replaceChildren(
        Object.assign(el("div", "empty"), {})
    );
    const empty = tracePanel.firstElementChild;
    empty.append(
        el("span", "empty-icon", "◈"),
        el("span", "", "Submit a question to inspect the live reasoning trace.")
    );
    traceCount.textContent = "0 steps";
    sourceUsed.textContent = "—";
    sourceBox.className = "source-box";
    rewriteBox.classList.add("hidden");
    rewrittenQuery.textContent = "";
}

function createWelcomeMessage() {
    const msg = el("div", "message assistant welcome-message");
    const avatar = el("div", "avatar", "AI");
    avatar.setAttribute("aria-hidden", "true");
    const bubble = el("div", "bubble private_kb");
    bubble.append(
        el("div", "welcome-eyebrow", "Ready to Assist"),
        el("strong", "", "How may I help with your IT infrastructure today?"),
        el(
            "p",
            "",
            "Begin with an internal policy question such as VPN access or password resets, or inquire about recent external vendor advisories to observe the controlled web fallback."
        )
    );
    msg.append(avatar, bubble);
    return msg;
}

// ==========================================
// HEALTH CHECK
// ==========================================

async function checkHealth() {
    try {
        const res = await fetch(HEALTH_URL, { cache: "no-store" });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const isOk = data.status === "ok";
        statusDot.classList.toggle("online", isOk);
        statusDot.classList.toggle("offline", !isOk);
        statusText.textContent = isOk ? "API Online" : "API Degraded";
        if (footerHealth) {
            footerHealth.textContent = isOk ? "API: Operational" : "API: Degraded";
        }
    } catch {
        statusDot.classList.remove("online");
        statusDot.classList.add("offline");
        statusText.textContent = "API Offline";
        if (footerHealth) {
            footerHealth.textContent = "API: Unreachable";
        }
    }
}

// ==========================================
// SCROLL, NAV, REVEAL & PARALLAX
// ==========================================

window.addEventListener("scroll", () => {
    siteNav.classList.toggle("scrolled", window.scrollY > 24);
}, { passive: true });

if (navToggle && mobileDrawer) {
    navToggle.addEventListener("click", () => {
        const expanded = navToggle.getAttribute("aria-expanded") === "true";
        navToggle.setAttribute("aria-expanded", String(!expanded));
        mobileDrawer.hidden = expanded;
    });

    mobileDrawer.querySelectorAll("a").forEach(link => {
        link.addEventListener("click", () => {
            navToggle.setAttribute("aria-expanded", "false");
            mobileDrawer.hidden = true;
        });
    });
}

const revealObserver = new IntersectionObserver(
    entries => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add("is-visible");
                revealObserver.unobserve(entry.target);
            }
        });
    },
    { threshold: 0.12, rootMargin: "0px 0px -32px 0px" }
);

document.querySelectorAll(".reveal").forEach(node => {
    if (prefersReducedMotion) {
        node.classList.add("is-visible");
    } else {
        revealObserver.observe(node);
    }
});

// Subtle pointer parallax on the hero architectural card
if (heroParallax && !prefersReducedMotion) {
    const mainCard = heroParallax.querySelector(".comp-card-main");
    if (mainCard) {
        heroParallax.addEventListener("pointermove", event => {
            const rect = heroParallax.getBoundingClientRect();
            const relX = (event.clientX - rect.left) / rect.width - 0.5;
            const relY = (event.clientY - rect.top) / rect.height - 0.5;
            mainCard.style.transform = `rotateY(${relX * 5}deg) rotateX(${-relY * 5}deg) translateZ(6px)`;
        });
        heroParallax.addEventListener("pointerleave", () => {
            mainCard.style.transform = "";
        });
    }
}

// ==========================================
// MARKDOWN & MESSAGE RENDERING
// ==========================================

function renderMarkdown(target, text) {
    if (window.marked && window.DOMPurify) {
        target.innerHTML = DOMPurify.sanitize(marked.parse(text), {
            FORBID_TAGS: ["img", "style", "form"],
        });
        target.querySelectorAll("a").forEach(openInNewTab);
    } else {
        target.textContent = text;
        target.style.whiteSpace = "pre-wrap";
    }
}

function renderUserMessage(question) {
    const message = el("div", "message user");
    message.append(el("div", "bubble", question));
    chat.append(message);
}

function renderBotMessage() {
    const message = el("div", "message assistant");
    const avatar = el("div", "avatar", "AI");
    avatar.setAttribute("aria-hidden", "true");
    const bubble = el("div", "bubble");
    bubble.append(el("div", "typing", "Agent is routing your question..."));
    message.append(avatar, bubble);
    chat.append(message);
    chat.scrollTop = chat.scrollHeight;
    return bubble;
}

function renderSources(citations) {
    const box = el("div", "sources");
    box.append(el("strong", "", "Sources"));
    const list = el("ul");
    const seen = new Set();

    for (const citation of citations) {
        const title = citation.title || "Source";
        const url = citation.url || "";
        const key = url || title;
        if (seen.has(key)) continue;
        seen.add(key);

        const item = el("li");
        if (/^https?:\/\//i.test(url)) {
            const link = el("a", "", title);
            link.href = url;
            openInNewTab(link);
            item.append(link);
        } else {
            item.textContent = title;
        }
        list.append(item);
    }

    box.append(list);
    return box;
}

function renderTrace(trace) {
    tracePanel.replaceChildren();
    if (!trace || trace.length === 0) {
        const empty = el("div", "empty");
        empty.append(el("span", "", "No execution trace returned."));
        tracePanel.append(empty);
        traceCount.textContent = "0 steps";
        return;
    }

    const list = el("ol");
    trace.forEach(step => {
        list.append(el("li", "", step));
    });
    tracePanel.append(list);
    traceCount.textContent = `${trace.length} ${trace.length === 1 ? "step" : "steps"}`;
}

function renderAnswer(box, data, originalQuestion) {
    box.replaceChildren();

    const source = data.source_used || "direct";
    box.className = `bubble ${source}`;

    const badge = el("div", `badge ${source}`, SOURCE_LABELS[source] || source);
    box.append(badge);

    const answer = el("div", "answer");
    renderMarkdown(answer, data.answer || "No answer was returned.");
    box.append(answer);

    if (data.citations?.length && source !== "insufficient_evidence") {
        box.append(renderSources(data.citations));
    }

    renderTrace(data.trace || []);
    sourceUsed.textContent = SOURCE_LABELS[source] || source;
    sourceBox.className = `source-box ${source}`;

    const rewritten = (data.rewritten_query || "").trim();
    if (rewritten && rewritten.toLowerCase() !== originalQuestion.toLowerCase()) {
        rewrittenQuery.textContent = rewritten;
        rewriteBox.classList.remove("hidden");
    } else {
        rewriteBox.classList.add("hidden");
        rewrittenQuery.textContent = "";
    }
}

// ==========================================
// CHAT API REQUEST
// ==========================================

async function ask(question, box) {
    setBusy(true);
    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question }),
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || `Server returned ${response.status}`);
        }

        renderAnswer(box, data, question);
    } catch (error) {
        box.className = "bubble insufficient_evidence";
        box.replaceChildren(el("div", "error", error.message || "Unable to reach the server."));
        sourceUsed.textContent = "Request Failed";
        sourceBox.className = "source-box";
        tracePanel.replaceChildren(el("div", "empty", "Execution halted due to an error."));
        traceCount.textContent = "0 steps";
        console.error("Chat API error:", error);
    } finally {
        setBusy(false);
        chat.scrollTop = chat.scrollHeight;
    }
}

function submitQuestion(text) {
    const question = text.trim();
    if (!question || busy) return;
    if (question.length < 2) {
        input.focus();
        return;
    }

    const welcome = chat.querySelector(".welcome-message");
    if (welcome) welcome.remove();

    tracePanel.replaceChildren(el("div", "empty", "Evaluating evidence and routing…"));
    traceCount.textContent = "Running…";
    sourceUsed.textContent = "Processing…";
    sourceBox.className = "source-box";
    rewriteBox.classList.add("hidden");

    renderUserMessage(question);
    const answerBox = renderBotMessage();

    input.value = "";
    input.style.height = "auto";
    charCount.textContent = "0 / 3000";

    ask(question, answerBox);
}

form.addEventListener("submit", event => {
    event.preventDefault();
    submitQuestion(input.value);
});

input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        form.requestSubmit();
    }
});

input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight + 2, 150)}px`;
    charCount.textContent = `${input.value.length} / 3000`;
});

examples.forEach(button => {
    button.addEventListener("click", () => {
        submitQuestion(button.textContent);
    });
});

if (resetChatBtn) {
    resetChatBtn.addEventListener("click", () => {
        if (busy) return;
        chat.replaceChildren(createWelcomeMessage());
        resetTrace();
        input.focus();
    });
}

// ==========================================
// DOCUMENT UPLOAD MODAL
// ==========================================

function openModal() {
    lastFocusedElement = document.activeElement;
    if (mobileDrawer) {
        mobileDrawer.hidden = true;
        navToggle?.setAttribute("aria-expanded", "false");
    }
    uploadStatus.textContent = "";
    uploadStatus.className = "upload-status";
    uploadModal.classList.remove("hidden");
    adminKey.focus();
}

function closeModal() {
    uploadModal.classList.add("hidden");
    if (lastFocusedElement && typeof lastFocusedElement.focus === "function") {
        lastFocusedElement.focus();
    }
}

uploadTriggers.forEach(btn => btn.addEventListener("click", openModal));
closeUpload.addEventListener("click", closeModal);

uploadModal.addEventListener("click", event => {
    if (event.target === uploadModal) closeModal();
});

document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !uploadModal.classList.contains("hidden")) {
        closeModal();
    }
});

if (toggleKeyVis) {
    toggleKeyVis.addEventListener("click", () => {
        const isPassword = adminKey.type === "password";
        adminKey.type = isPassword ? "text" : "password";
        toggleKeyVis.textContent = isPassword ? "Hide" : "Show";
    });
}

function updateSelectedFile(file) {
    if (!file) {
        dropzoneTitle.textContent = "Click to browse or drop a file here";
        dropzoneSub.textContent = "PDF, DOCX, MD, or TXT · Maximum 10 MB";
        return;
    }
    dropzoneTitle.textContent = file.name;
    dropzoneSub.textContent = `${formatBytes(file.size)} · Ready to index`;
}

fileInput.addEventListener("change", () => {
    updateSelectedFile(fileInput.files[0]);
});

if (dropzone) {
    ["dragenter", "dragover"].forEach(evtName => {
        dropzone.addEventListener(evtName, event => {
            event.preventDefault();
            dropzone.classList.add("dragover");
        });
    });

    ["dragleave", "drop"].forEach(evtName => {
        dropzone.addEventListener(evtName, event => {
            event.preventDefault();
            dropzone.classList.remove("dragover");
        });
    });

    dropzone.addEventListener("drop", event => {
        const files = event.dataTransfer?.files;
        if (files && files.length > 0) {
            fileInput.files = files;
            updateSelectedFile(files[0]);
        }
    });
}

uploadBtn.addEventListener("click", async () => {
    const file = fileInput.files[0];
    const key = adminKey.value.trim();

    uploadStatus.className = "upload-status";

    if (!key) {
        uploadStatus.classList.add("error");
        uploadStatus.textContent = "Please enter the administrator API key.";
        adminKey.focus();
        return;
    }

    if (!file) {
        uploadStatus.classList.add("error");
        uploadStatus.textContent = "Please select a document to index.";
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    uploadBtn.disabled = true;
    uploadBtn.textContent = "Indexing Document…";
    uploadStatus.textContent = "Uploading, chunking, and embedding into Pinecone…";

    try {
        const response = await fetch(UPLOAD_URL, {
            method: "POST",
            headers: { "x-admin-key": key },
            body: formData,
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Document upload failed.");
        }

        const fileName = data.original_filename || data.file || file.name;
        const chunks = data.chunks_created ?? data.chunks ?? 0;
        const vectors = data.vectors_created ?? chunks;

        uploadStatus.classList.add("success");
        uploadStatus.textContent = `Indexed "${fileName}" — ${chunks} chunks (${vectors} vectors) added to Pinecone.`;
        fileInput.value = "";
        updateSelectedFile(null);
    } catch (error) {
        uploadStatus.classList.add("error");
        uploadStatus.textContent = error.message || "Upload failed.";
        console.error("Upload error:", error);
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = "Index Document";
    }
});

// Initialize health check on load
checkHealth();
