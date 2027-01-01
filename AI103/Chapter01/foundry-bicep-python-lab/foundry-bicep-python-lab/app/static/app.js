const $ = (id) => document.getElementById(id);
const log = $("log"), input = $("input"), send = $("send"), reset = $("reset");

// textContent, never innerHTML: model output is untrusted text.
function add(kind, text = "") {
  $("empty").hidden = true;
  const el = document.createElement("div");
  el.className = kind;
  el.textContent = text;
  log.append(el);
  log.scrollTop = log.scrollHeight;
  return el;
}

async function refresh(redrawChat) {
  const data = await (await fetch("/api/messages")).json();
  $("sent").replaceChildren(...data.next_request.map((m) => {
    const li = document.createElement("li");
    const role = document.createElement("b");
    role.textContent = m.role;
    li.append(role, m.content.trim());
    return li;
  }));
  if (redrawChat) data.history.forEach((m) => add(m.role, m.content));
}

async function ask(message) {
  add("user", message);
  const reply = add("assistant");
  let failed = false;
  const fail = (text) => { failed = true; if (!reply.textContent) reply.remove(); add("error", text); };
  const handle = (event) => {
    if (event.text) { reply.textContent += event.text; log.scrollTop = log.scrollHeight; }
    if (event.usage) $("usage").textContent =
      `Last request: ${event.usage.input} tokens in, ${event.usage.output} out, ${event.usage.total} total.`;
    if (event.error) fail(event.error);
  };
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    if (!res.ok) return fail((await res.json()).error);
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      const lines = (buffer + value).split("\n");
      buffer = lines.pop();
      lines.forEach((line) => handle(JSON.parse(line)));
    }
    if (!reply.textContent && !failed) fail("The model returned an empty reply.");
  } catch {
    fail("Lost contact with the Python server. Is it still running?");
  }
}

$("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  input.value = "";
  send.disabled = reset.disabled = true;
  await ask(message);
  await refresh(false).catch(() => {});
  send.disabled = reset.disabled = false;
  input.focus();
});

input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    $("form").requestSubmit();
  }
});

reset.addEventListener("click", async () => {
  await fetch("/api/reset", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
  location.reload();
});

refresh(true);
