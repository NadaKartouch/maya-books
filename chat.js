/**
 * chat.js — Bookseller chat logic
 * Rule-based conversation engine. Ready to swap getReply() for an LLM call.
 *
 * Conversation flow:
 *   idle → Margaret greets → user replies → askMood → user replies → askLength
 *   → user replies → recommend → open-ended follow-up
 */

// ── State ─────────────────────────────────────────────────────────────────────
let chatState = {};

function resetState() {
  chatState = { step: 'idle', mood: null, genre: null, length: null, keywords: [] };
}

// ── Response banks ────────────────────────────────────────────────────────────
const LINES = {
  greeting: [
    "Ah, welcome! Pull up a chair. What kind of story are you in the mood for today?",
    "Hello there! I was just shelving some wonderful new arrivals. What brings you in today?",
    "Good to see you! Are you looking for something specific, or shall we explore together?",
  ],
  askMood: [
    "Lovely! And how are you feeling today — do you want something light and fun, or perhaps something deeper and thought-provoking?",
    "Wonderful. Are you in the mood for an escape, or something that makes you think?",
    "Great choice! Would you like something cozy and comforting, or a bit more intense and gripping?",
  ],
  askLength: [
    "Perfect. Do you prefer a quick read you can finish in a weekend, or a long epic you can really sink into?",
    "Got it! Are you after something short and satisfying, or a big book you can live in for a while?",
    "Noted! Short and sweet, or a proper doorstop of a book?",
  ],
  searching: [
    "Hmm, let me have a look through the shelves...",
    "Oh, I think I know just the thing. Give me a moment...",
    "Excellent taste! Let me find something perfect for you...",
  ],
  found: [
    "Here we go — I think you'll love these:",
    "These should be right up your alley:",
    "I've pulled a few I think you'll enjoy:",
  ],
  followUp: [
    "Would you like something different? Tell me more about what you're after.",
    "Not quite right? Tell me what you'd change and I'll dig deeper.",
    "Happy to keep looking! What else can you tell me about what you're in the mood for?",
  ],
  unknown: [
    "Interesting! Tell me a bit more — what kind of stories do you usually enjoy?",
    "I'd love to help! Could you tell me more about what you're looking for?",
    "Hmm, I want to make sure I find you the perfect book. What genres or themes do you enjoy?",
  ],
};

// ── Keyword maps ──────────────────────────────────────────────────────────────
const MOOD_MAP = {
  happy:       ['happy', 'fun', 'funny', 'light', 'cheerful', 'comedy', 'humor', 'laugh', 'cozy', 'feelgood', 'feel good', 'uplifting'],
  sad:         ['sad', 'cry', 'emotional', 'moving', 'tearjerker', 'melancholy', 'grief', 'touching'],
  adventurous: ['adventure', 'exciting', 'action', 'thrill', 'journey', 'quest', 'explore'],
  thoughtful:  ['think', 'deep', 'philosophical', 'meaning', 'literary', 'complex', 'profound', 'intellectual'],
  romantic:    ['romance', 'love', 'relationship', 'heart', 'passion', 'swoony'],
  scary:       ['scary', 'horror', 'dark', 'creepy', 'ghost', 'thriller', 'suspense', 'chilling'],
  fantastical: ['magic', 'fantasy', 'wizard', 'dragon', 'mythical', 'fairy', 'enchanted'],
  futuristic:  ['future', 'space', 'sci-fi', 'science fiction', 'robot', 'dystopia', 'alien', 'cyberpunk'],
};

const GENRE_MAP = {
  'Fiction':         ['fiction', 'novel', 'story', 'literary'],
  'Mystery':         ['mystery', 'detective', 'crime', 'whodunit', 'murder', 'noir'],
  'Romance':         ['romance', 'love story', 'romantic'],
  'Science Fiction': ['sci-fi', 'science fiction', 'space', 'futuristic', 'dystopia', 'scifi'],
  'Fantasy':         ['fantasy', 'magic', 'wizard', 'dragon', 'mythical', 'epic fantasy'],
  'Classics':        ['classic', 'classics', 'timeless', 'vintage', 'old book'],
  'Biography':       ['biography', 'memoir', 'true story', 'real life', 'autobiography', 'nonfiction'],
  'History':         ['history', 'historical', 'war', 'ancient', 'historical fiction'],
  'Self-Help':       ['self-help', 'self help', 'motivation', 'productivity', 'growth', 'mindset', 'wellness'],
  'Horror':          ['horror', 'scary', 'ghost', 'supernatural', 'terrifying'],
  'Adventure':       ['adventure', 'action', 'quest', 'journey', 'survival'],
  'Poetry':          ['poetry', 'poems', 'verse', 'poet'],
};

// ── Helpers ───────────────────────────────────────────────────────────────────
function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }

function detectGenre(text) {
  const lower = text.toLowerCase();
  for (const [genre, kws] of Object.entries(GENRE_MAP)) {
    if (kws.some(kw => lower.includes(kw))) return genre;
  }
  return null;
}

function detectMood(text) {
  const lower = text.toLowerCase();
  for (const [mood, kws] of Object.entries(MOOD_MAP)) {
    if (kws.some(kw => lower.includes(kw))) return mood;
  }
  return null;
}

// Extract all meaningful search terms from free-form user input.
// This includes genre/mood keywords AND any content words (places, themes, topics).
const STOP_WORDS = new Set([
  'a','an','the','i','me','my','want','would','like','looking','for','book','books',
  'about','something','some','any','give','me','find','can','you','please','suggest',
  'recommendation','recommendations','read','reading','good','great','nice','really',
  'set','in','is','are','was','were','be','been','being','have','has','had','do',
  'does','did','will','would','could','should','may','might','shall','that','this',
  'with','and','or','but','of','to','from','by','on','at','it','its','story','stories',
  'novel','novels','fiction','nonfiction','genre','type','kind','sort','bit','more',
  'tell','know','think','feel','get','go','make','take','see','look','need','also',
]);

function extractSearchTerms(text) {
  const lower = text.toLowerCase();

  // 1. Named genre/mood keywords
  const found = [];
  [...Object.values(GENRE_MAP).flat(), ...Object.values(MOOD_MAP).flat()]
    .forEach(kw => { if (lower.includes(kw)) found.push(kw); });

  // 2. Quoted titles
  (text.match(/"([^"]+)"/g) || []).forEach(q => found.push(q.replace(/"/g, '').toLowerCase()));

  // 3. All meaningful content words (topics, places, themes, names)
  lower
    .replace(/[^a-z0-9\s'-]/g, ' ')
    .split(/\s+/)
    .filter(w => w.length > 2 && !STOP_WORDS.has(w))
    .forEach(w => found.push(w));

  // 4. Multi-word phrases (bigrams) for things like "north africa", "world war"
  const words = lower.replace(/[^a-z0-9\s]/g, ' ').split(/\s+/).filter(w => w.length > 1);
  for (let i = 0; i < words.length - 1; i++) {
    const bigram = `${words[i]} ${words[i+1]}`;
    if (!STOP_WORDS.has(words[i]) && !STOP_WORDS.has(words[i+1])) {
      found.push(bigram);
    }
  }

  return [...new Set(found)];
}

// ── Core reply logic ──────────────────────────────────────────────────────────
function getReply(userText) {
  const lower    = userText.toLowerCase();
  const genre    = detectGenre(lower);
  const mood     = detectMood(lower);
  const terms    = extractSearchTerms(userText);

  // Accumulate context across the whole conversation
  if (genre) chatState.genre = genre;
  if (mood)  chatState.mood  = mood;
  terms.forEach(t => { if (!chatState.keywords.includes(t)) chatState.keywords.push(t); });

  switch (chatState.step) {

    case 'waitingFirst':
      chatState.step = 'waitingMood';
      // If they already gave us enough to search, skip straight to length question
      if (genre || mood || terms.length > 2) {
        chatState.step = 'waitingLength';
        return { text: pick(LINES.askLength), recommend: false };
      }
      return { text: pick(LINES.askMood), recommend: false };

    case 'waitingMood':
      chatState.step = 'waitingLength';
      return { text: pick(LINES.askLength), recommend: false };

    case 'waitingLength':
      chatState.step = 'recommend';
      if (lower.includes('short') || lower.includes('quick') || lower.includes('weekend')) {
        chatState.length = 'short';
      } else if (lower.includes('long') || lower.includes('epic') || lower.includes('big')) {
        chatState.length = 'long';
      }
      return { text: pick(LINES.searching), recommend: true };

    case 'recommend':
      // Any follow-up — always try to search with updated context
      if (terms.length > 0) {
        return { text: pick(LINES.searching), recommend: true };
      }
      return { text: pick(LINES.followUp), recommend: false };

    default:
      return { text: pick(LINES.unknown), recommend: false };
  }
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

  // Show greeting then wait for user's first message
  setTimeout(() => {
    appendMessage('bookseller', pick(LINES.greeting));
    chatState.step = 'waitingFirst';
  }, 300);
}

async function sendMessage() {
  const input = document.getElementById('chatInput');
  const text  = input.value.trim();
  if (!text || input.disabled) return;
  input.value = '';

  appendMessage('user', text);
  setChatInputDisabled(true);

  await delay(500);

  const reply = getReply(text);
  appendMessage('bookseller', reply.text);

  if (reply.recommend) {
    await delay(700);
    const recArea = document.getElementById('chatRecommendations');
    recArea.innerHTML = '<p class="loading">Browsing the shelves</p>';

    await loadBooks();

    // Build search terms: accumulated keywords + genre + mood
    const searchTerms = [...chatState.keywords];
    if (chatState.genre) searchTerms.push(chatState.genre);
    if (chatState.mood)  searchTerms.push(chatState.mood);

    const books = getBooksByKeywords(searchTerms.length > 0 ? searchTerms : ['fiction'], 8);
    appendMessage('bookseller', pick(LINES.found));
    renderBooks(books, 'chatRecommendations', "Margaret's Picks for You");
  }

  setChatInputDisabled(false);
  document.getElementById('chatInput').focus();
}

function delay(ms) { return new Promise(r => setTimeout(r, ms)); }
