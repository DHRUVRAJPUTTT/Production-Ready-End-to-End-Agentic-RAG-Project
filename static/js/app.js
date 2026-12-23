// Change this if your FastAPI route is different
const API_URL = "/api/chat";

const chat = document.getElementById("chat");
const welcome = document.getElementById("welcome");
const form = document.getElementById("composer");
const input = document.getElementById("input");
const send = document.getElementById("send");
const newChat = document.getElementById("newChat");

const SOURCE_LABELS = {
    private_kb: "From the company knowledge base",
    web_search: "From the web. Check with IT before changing a work device.",
    insufficient_evidence: "Not enough reliable evidence",
};

let busy = false;

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
}

function setBusy(value) {
    busy = value;
    send.disabled = value;
    newChat.disabled = value;
}

function openInNewTab(link) {
    link.target = "_blank";
    link.rel = "noopener noreferrer";
}

// Answers can include web content, so always sanitise before using innerHTML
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

function renderSources(citations) {
    const list = el("ul");
    const seen = new Set();

    for (const { title, url } of citations) {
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

    const box = el("div", "sources");
    box.append(el("strong", "", "Sources"), list);
    return box;
}

function renderTrace(trace) {
    const details = el("details", "trace");
    const list = el("ol");
    trace.forEach((step) => list.append(el("li", "", step)));
    details.append(el("summary", "", "How this was answered"), list);
    return details;
}

function renderAnswer(box, data) {
    const source = data.source_used || "direct";
    box.className = `msg bot ${source}`;
    box.replaceChildren();

    if (SOURCE_LABELS[source]) {
        box.append(el("div", "badge", SOURCE_LABELS[source]));
    }

    const answer = el("div", "answer");
    renderMarkdown(answer, data.answer || "No answer was returned.");
    box.append(answer);

    // The backend can leave old web citations on an "insufficient" result
    if (data.citations?.length && source !== "insufficient_evidence") {
        box.append(renderSources(data.citations));
    }

    if (data.trace?.length) box.append(renderTrace(data.trace));
}

async function ask(question, box) {
    setBusy(true);
    box.className = "msg bot";
    box.replaceChildren(el("div", "typing", "Working on it…"));

    try {
        const res = await fetch(API_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question }),
        });
        if (!res.ok) throw new Error(`Server returned ${res.status}`);
        renderAnswer(box, await res.json());
    } catch (error) {
        box.className = "msg bot error";
        const retry = el("button", "retry", "Try again");
        retry.type = "button";
        retry.onclick = () => !busy && ask(question, box);
        box.replaceChildren(
            el("div", "badge", "Couldn’t get an answer"),
            el("p", "", `${error.message}. Check that the backend is running.`),
            retry
        );
    } finally {
        setBusy(false);
        box.scrollIntoView({ block: "start" });
    }
}

function submit(text) {
    const question = text.trim();
    if (!question || busy) return;

    welcome.hidden = true;
    const box = el("div", "msg bot");
    chat.append(el("div", "msg user", question), box);
    input.value = "";
    input.style.height = "auto";
    chat.scrollTop = chat.scrollHeight;
    ask(question, box);
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    submit(input.value);
});

// Enter sends, Shift+Enter adds a new line
input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        form.requestSubmit();
    }
});

input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = `${input.scrollHeight + 2}px`;
});

welcome.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => submit(button.textContent));
});

newChat.addEventListener("click", () => {
    chat.querySelectorAll(".msg").forEach((message) => message.remove());
    welcome.hidden = false;
    input.focus();
});