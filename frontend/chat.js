/**
 * chat.js — Bookseller chat logic
 * Agentic conversation engine powered by a local Ollama model via the backend.
 * The backend handles all NLU, tool-calling, and book retrieval.
 */

// ── State ─────────────────────────────────────────────────────────────────────
let chatState = {};
const CHAT_API = 'http://localhost:8000/chat/message';

function resetState() {
  chatState = { history: [], lastRecommended: false };
}

// ── Greeting lines (still shown locally before the agent takes over) ──────────
const GREETINGS = [
  "Ah, welcome! Pull up a chair. What kind of story are you in the mood for today?",
  "Hello there! I was just shelving some wonderful new arrivals. What brings you in today?",
  "Good to see you! I'm Maya — are you looking for something specific, or shall we explore together?",
];

function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }

// ── Core: call the agentic backend ────────────────────────────────────────────
async function getReply(userText, lastRecommended) {
  const res = await fetch(CHAT_API, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      history: chatState.history,
      message: userText,
      last_recommended: lastRecommended,
    }),
  });

  if (!res.ok) throw new Error(`Backend error: ${res.status}`);
  const data = await res.json();

  chatState.history.push({ role: 'user',       text: userText   });
  chatState.history.push({ role: 'bookseller', text: data.reply });
  // Only flip lastRecommended to true when books are shown.
  // Keep it true until the NEXT user message is sent (handled in sendMessage).
  if (data.should_recommend) chatState.lastRecommended = true;

  return data;
}

// ── DOM helpers ───────────────────────────────────────────────────────────────
function appendMessage(role, text) {
  const messagesEl = document.getElementById('chatMessages');
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  div.innerHTML = `<div class="msg-bubble">${escHtml(text)}</div>`;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function setChatInputDisabled(disabled) {
  document.getElementById('chatInput').disabled = disabled;
  document.querySelector('.chat-input-area button').disabled = disabled;
}

// ── Public API ────────────────────────────────────────────────────────────────
function initChat() {
  resetState();
  document.getElementById('chatMessages').innerHTML = '';
  document.getElementById('chatRecommendations').innerHTML = '';
  setChatInputDisabled(false);

  setTimeout(() => {
    appendMessage('bookseller', pick(GREETINGS));
  }, 300);
}

async function sendMessage() {
  const input = document.getElementById('chatInput');
  const text  = input.value.trim();
  if (!text || input.disabled) return;
  input.value = '';

  appendMessage('user', text);
  setChatInputDisabled(true);

  // Consume the lastRecommended flag — it was set by the previous turn
  const wasRecommended = chatState.lastRecommended;
  chatState.lastRecommended = false;

  const recArea = document.getElementById('chatRecommendations');

  try {
    // Show a thinking indicator
    appendMessage('bookseller', 'Let me have a think...');
    const lastMsg = document.querySelector('#chatMessages .msg.bookseller:last-child .msg-bubble');

    const data = await getReply(text, wasRecommended);

    // Replace the thinking bubble with the real reply
    if (lastMsg) lastMsg.textContent = data.reply;
    else appendMessage('bookseller', data.reply);

    if (data.should_recommend && data.books && data.books.length > 0) {
      await delay(400);
      renderBooks(data.books, 'chatRecommendations', "Maya's Picks for You");
    }
  } catch (err) {
    appendMessage('bookseller', `Sorry, something went wrong: ${err.message}`);
    console.error(err);
  }

  setChatInputDisabled(false);
  document.getElementById('chatInput').focus();
}

function delay(ms) { return new Promise(r => setTimeout(r, ms)); }
