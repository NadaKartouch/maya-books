/**
 * chat.js — Bookseller chat logic
 * Agentic conversation engine powered by a local Ollama model via the backend.
 * The backend handles all NLU, tool-calling, and book retrieval.
 */

// ── State ─────────────────────────────────────────────────────────────────────
let chatState = {};
const CHAT_API = 'http://localhost:8000/chat/message';

// Stores the last set of books returned by the backend, keyed by title
let chatBooksMap = {};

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
  // Reset compare state on chat init
  selectedForCompare = [];
  const oldBtn = document.getElementById('compareBtn');
  if (oldBtn) oldBtn.style.display = 'none';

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
      // Reset compare selections so old checks don't bleed into new results
      selectedForCompare = [];
      chatBooksMap = {};
      data.books.forEach(b => { chatBooksMap[b.title] = b; });
      const oldBtn = document.getElementById('compareBtn');
      if (oldBtn) oldBtn.style.display = 'none';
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

// ── Compare Books Feature ──────────────────────────────────────────────────────

let selectedForCompare = [];

window.toggleCompare = function(checkbox, title) {
  if (checkbox.checked) {
    if (selectedForCompare.length >= 2) {
      alert("You can only compare 2 books at a time!");
      checkbox.checked = false;
      return;
    }
    selectedForCompare.push(title);
  } else {
    selectedForCompare = selectedForCompare.filter(t => t !== title);
  }
  updateCompareButton();
};

function updateCompareButton() {
  let btn = document.getElementById("compareBtn");
  if (!btn) {
    btn = document.createElement("button");
    btn.id = "compareBtn";
    btn.className = "compare-btn";
    btn.style.marginTop = "1rem";
    btn.style.padding = "0.85rem 2rem";
    btn.style.width = "100%";
    btn.style.cursor = "pointer";
    btn.style.backgroundColor = "var(--red-accent)";
    btn.style.color = "var(--cream)";
    btn.style.border = "none";
    btn.style.borderRadius = "8px";
    btn.style.fontFamily = "'Playfair Display', serif";
    btn.style.fontSize = "1rem";
    btn.style.boxShadow = "0 4px 12px rgba(139, 32, 32, 0.4)";
    btn.style.transition = "background 0.2s, transform 0.15s";
    btn.onclick = executeCompare;
    const recArea = document.getElementById('chatRecommendations');
    recArea.parentNode.insertBefore(btn, recArea);
  }

  if (selectedForCompare.length === 2) {
    btn.style.display = "block";
    btn.textContent = "⚖️ Compare Selected Books";
  } else {
    btn.style.display = "none";
  }
}

async function executeCompare() {
  if (selectedForCompare.length !== 2) return;
  // Use the chatBooksMap populated when books were rendered — these are the
  // actual backend objects, not the local CSV, so lookup is guaranteed to work
  const book1 = chatBooksMap[selectedForCompare[0]] || null;
  const book2 = chatBooksMap[selectedForCompare[1]] || null;
  if (!book1 || !book2) {
    console.error('Compare: could not find books in chatBooksMap', selectedForCompare, chatBooksMap);
    alert('Could not find book data for comparison. Please try again.');
    return;
  }

  // hide button and clear checkboxes
  document.getElementById("compareBtn").style.display = "none";
  document.querySelectorAll('.compare-checkbox:checked').forEach(cb => cb.checked = false);
  selectedForCompare = [];

  appendMessage('user', `Can you compare "${book1.title}" and "${book2.title}"?`);
  setChatInputDisabled(true);
  appendMessage('bookseller', 'Let me take a look at those two...');

  try {
    const res = await fetch('http://localhost:8000/books/compare', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book1, book2 })
    });
    if (!res.ok) throw new Error("Comparison failed");
    const data = await res.json();

    const lastMsg = document.querySelector('#chatMessages .msg.bookseller:last-child .msg-bubble');
    if (lastMsg) {
      // Strip markdown bold markers for clean plain text speech
      const plainText = data.comparison.replace(/\*\*(.*?)\*\*/g, '$1');
      lastMsg.innerHTML = escHtml(data.comparison).replace(/\n/g, '<br/>');
      // Append TTS button
      const ttsBtn = document.createElement('button');
      ttsBtn.className = 'tts-btn';
      ttsBtn.title = 'Listen to comparison';
      ttsBtn.textContent = '🎙️';
      ttsBtn.style.display = 'inline-flex';
      ttsBtn.style.marginTop = '0.6rem';
      ttsBtn.onclick = () => speakComparison(plainText, ttsBtn);
      lastMsg.appendChild(ttsBtn);
    }
  } catch(e) {
    const lastMsg = document.querySelector('#chatMessages .msg.bookseller:last-child .msg-bubble');
    if (lastMsg) lastMsg.textContent = `Sorry, I had trouble comparing those: ${e.message}`;
  }
  setChatInputDisabled(false);
}

function speakComparison(text, btn) {
  if (!window.speechSynthesis) return;

  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    btn.textContent = '🎙️';
    return;
  }

  const utter = new SpeechSynthesisUtterance(text);
  utter.rate  = 0.95;
  utter.pitch = 1.05;

  // Prefer British female voice — same priority list as book card TTS
  const voices = window.speechSynthesis.getVoices();
  const preferred = [
    'Google UK English Female',
    'Microsoft Libby Online (Natural) - English (United Kingdom)',
    'Microsoft Mia Online (Natural) - English (United Kingdom)',
    'Microsoft Sonia Online (Natural) - English (United Kingdom)',
  ];
  let voice = null;
  for (const name of preferred) {
    voice = voices.find(v => v.name === name);
    if (voice) break;
  }
  if (!voice) voice = voices.find(v => v.lang === 'en-GB' && /female/i.test(v.name));
  if (!voice) voice = voices.find(v => v.lang === 'en-GB');
  if (!voice) voice = voices.find(v => /female/i.test(v.name));
  if (voice) utter.voice = voice;

  utter.onstart = () => { btn.textContent = '⏹️'; };
  utter.onend   = () => { btn.textContent = '🎙️'; };
  utter.onerror = () => { btn.textContent = '🎙️'; };
  window.speechSynthesis.speak(utter);
}
