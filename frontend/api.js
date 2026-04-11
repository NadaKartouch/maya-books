/**
 * api.js — Book data layer
 * Supports: https://www.kaggle.com/datasets/mihikaajayjadhav/books-dataset-15k-books-across-100-categories
 * Expected CSV columns: Title, Author, Genre, Sub-Genre, Description, Rating, No. of ratings, URL
 *
 * Drop the downloaded CSV (rename to books.csv) into the project root.
 */

let booksDB = [];
let dataLoaded = false;

// ── Normalise a raw CSV row into a consistent internal shape ──────────────────
function normalise(row) {
  // New dataset  (Title / Author / Genre / Rating / URL)
  // Old dataset  (title / authors / categories / average_rating / thumbnail)
  return {
    title:          row.Title          || row.title          || '',
    authors:        row.Author         || row.authors        || '',
    categories:     row.Genre          || row.categories     || '',
    subGenre:       row['Sub-Genre']   || '',
    description:    row.Description    || row.description    || '',
    average_rating: row.Rating         || row.average_rating || '',
    num_ratings:    row['No. of ratings'] || row.ratings_count || '',
    thumbnail:      row.URL            || row.thumbnail      || '',
  };
}

// ── Category matching (works on the Genre / Sub-Genre fields) ─────────────────
const CATEGORY_MAP = {
  'Fiction':         r => /fiction|novel/i.test(r.categories + ' ' + r.subGenre),
  'Mystery':         r => /mystery|thriller|crime|detective/i.test(r.categories + ' ' + r.subGenre),
  'Romance':         r => /romance|love/i.test(r.categories + ' ' + r.subGenre),
  'Science Fiction': r => /science.fiction|sci.fi|scifi|space|dystop/i.test(r.categories + ' ' + r.subGenre),
  'Fantasy':         r => /fantasy|magic|wizard|dragon/i.test(r.categories + ' ' + r.subGenre),
  'Classics':        r => /classic/i.test(r.categories + ' ' + r.subGenre),
  'Biography':       r => /biograph|memoir|autobiography/i.test(r.categories + ' ' + r.subGenre),
  'History':         r => /histor/i.test(r.categories + ' ' + r.subGenre),
  'Self-Help':       r => /self.help|personal.develop|motivat|spirit/i.test(r.categories + ' ' + r.subGenre),
  'Horror':          r => /horror|ghost|supernatural/i.test(r.categories + ' ' + r.subGenre),
  'Adventure':       r => /adventure|action/i.test(r.categories + ' ' + r.subGenre),
  'Poetry':          r => /poet/i.test(r.categories + ' ' + r.subGenre),
  'Computers':       r => /computer|program|software|tech|data/i.test(r.categories + ' ' + r.subGenre),
  'Business':        r => /business|econom|finance|money|management/i.test(r.categories + ' ' + r.subGenre),
  'Cooking':         r => /cook|food|recipe|culinary/i.test(r.categories + ' ' + r.subGenre),
  'Art':             r => /art|design|paint|photo/i.test(r.categories + ' ' + r.subGenre),
  'Philosophy':      r => /philosophy|ethics|logic/i.test(r.categories + ' ' + r.subGenre),
};

// ── Load & parse ──────────────────────────────────────────────────────────────
async function loadBooks() {
  if (dataLoaded) return booksDB;
  return new Promise((resolve) => {
    Papa.parse('books.csv', {
      download: true,
      header: true,
      skipEmptyLines: true,
      complete(results) {
        booksDB = results.data
          .map(normalise)
          .filter(b => b.title && b.authors);
        dataLoaded = true;
        resolve(booksDB);
      },
      error(err) {
        console.warn('CSV load failed, using sample data:', err);
        booksDB = getSampleBooks();
        dataLoaded = true;
        resolve(booksDB);
      }
    });
  });
}

// ── Query helpers ─────────────────────────────────────────────────────────────
function getTopRated(books, n = 8) {
  return [...books]
    .filter(b => b.average_rating && parseFloat(b.average_rating) > 0)
    .sort((a, b) => parseFloat(b.average_rating) - parseFloat(a.average_rating))
    .slice(0, n);
}

function searchByTitle(query, n = 10) {
  const q = query.toLowerCase();
  return booksDB
    .filter(b => b.title.toLowerCase().includes(q) || b.authors.toLowerCase().includes(q))
    .slice(0, n);
}

function getByCategory(categoryName, n = 12) {
  const matcher = CATEGORY_MAP[categoryName];
  if (!matcher) return getTopRated(booksDB, n);
  const matches = booksDB.filter(matcher);
  return getTopRated(matches.length > 0 ? matches : booksDB, n);
}

function getSimilarBooks(seedBooks, n = 8) {
  const genres  = new Set();
  const authors = new Set();
  seedBooks.forEach(b => {
    if (b.categories) b.categories.split(/[,;|]/).forEach(g => genres.add(g.trim().toLowerCase()));
    if (b.subGenre)   b.subGenre.split(/[,;|]/).forEach(g => genres.add(g.trim().toLowerCase()));
    if (b.authors)    authors.add(b.authors.toLowerCase());
  });
  const seedTitles = new Set(seedBooks.map(b => b.title.toLowerCase()));

  let scored = booksDB
    .filter(b => !seedTitles.has(b.title.toLowerCase()))
    .map(b => {
      let score = 0;
      const catText = `${b.categories} ${b.subGenre}`.toLowerCase();
      catText.split(/[,;|\s]+/).forEach(g => { if (genres.has(g)) score += 2; });
      if (b.authors && authors.has(b.authors.toLowerCase())) score += 3;
      if (b.average_rating) score += parseFloat(b.average_rating) * 0.5;
      return { ...b, _score: score };
    })
    .filter(b => b._score > 0)
    .sort((a, b) => b._score - a._score);

  if (scored.length < n) scored = [...scored, ...getTopRated(booksDB, n)];

  const seen = new Set();
  return scored.filter(b => {
    if (seen.has(b.title)) return false;
    seen.add(b.title);
    return true;
  }).slice(0, n);
}

function getBooksByKeywords(keywords, n = 8) {
  if (!keywords || keywords.length === 0) return getTopRated(booksDB, n);

  // Separate bigrams (phrases) from single words — phrases score higher
  const phrases = keywords.filter(k => k.includes(' '));
  const words   = keywords.filter(k => !k.includes(' '));

  let scored = booksDB.map(b => {
    const searchText = [b.title, b.authors, b.categories, b.subGenre, b.description]
      .join(' ').toLowerCase();

    let score = 0;

    // Phrase matches score 3x (e.g. "north africa", "world war")
    phrases.forEach(p => { if (searchText.includes(p)) score += 3; });

    // Single word matches
    words.forEach(w => { if (searchText.includes(w)) score += 1; });

    // Boost for title matches (most relevant)
    const titleLower = b.title.toLowerCase();
    phrases.forEach(p => { if (titleLower.includes(p)) score += 4; });
    words.forEach(w =>   { if (titleLower.includes(w)) score += 2; });

    // Rating nudge so equally-matched books surface better ones first
    if (b.average_rating) score += parseFloat(b.average_rating) * 0.2;

    return { ...b, _score: score };
  })
  .filter(b => b._score > 0)
  .sort((a, b) => b._score - a._score);

  // If nothing matched at all, fall back to top rated
  return scored.length >= 1 ? scored.slice(0, n) : getTopRated(booksDB, n);
}

// ── Render ────────────────────────────────────────────────────────────────────
function renderBooks(books, containerId, title = 'Recommendations') {
  const container = document.getElementById(containerId);
  if (!container) return;
  if (!books || books.length === 0) {
    container.innerHTML = '<p class="loading">No books found. Try a different search.</p>';
    return;
  }
  container.innerHTML = `
    <p class="rec-title">${title}</p>
    <div class="books-grid">${books.map(bookCardHTML).join('')}</div>`;
}

function bookCardHTML(book) {
  const rating   = book.average_rating ? `⭐ ${parseFloat(book.average_rating).toFixed(1)}` : '';
  const genre    = book.categories ? book.categories.split(/[,;|]/)[0].trim() : '';
  const sub      = book.subGenre   ? book.subGenre.split(/[,;|]/)[0].trim()   : '';
  const descFull = book.description || '';
  const descShort = descFull.length > 120 ? descFull.substring(0, 120) + '…' : descFull;
  const cover    = book.thumbnail
    ? `<img class="book-cover" src="${escHtml(book.thumbnail)}" alt="${escHtml(book.title)}" onerror="this.style.display='none';this.nextElementSibling.style.display='flex'" loading="lazy" /><div class="book-cover-placeholder" style="display:none">📚</div>`
    : `<div class="book-cover-placeholder">📚</div>`;

  // Encode full description safely for inline data attribute
  const descAttr = escHtml(descFull);

  return `
    <div class="book-card" onclick="toggleBookExpand(this)" data-desc="${descAttr}">
      ${cover}
      <div class="book-info">
        <div class="book-title">
          ${escHtml(book.title)}
          <label style="float:right; font-size:12px; font-weight:normal; cursor:pointer;" onclick="event.stopPropagation()">
            <input type="checkbox" class="compare-checkbox" onchange="window.toggleCompare && window.toggleCompare(this, '${escHtml(book.title).replace(/'/g, "\\'")}')" /> Compare
          </label>
        </div>
        <div class="book-author">${escHtml(book.authors)}</div>
        ${genre ? `<span class="book-genre">${escHtml(genre)}${sub ? ' · ' + escHtml(sub) : ''}</span>` : ''}
        ${rating ? `<div class="book-rating">${rating}</div>` : ''}
        <div class="book-desc book-desc-short">${escHtml(descShort)}</div>
        <div class="book-desc book-desc-full" style="display:none">${escHtml(descFull)}</div>
        <button class="tts-btn" title="Listen to description" onclick="event.stopPropagation(); speakDescription(this)" style="display:none">
          🎙️
        </button>
      </div>
    </div>`;
}

function toggleBookExpand(card) {
  const isExpanded = card.classList.contains('expanded');
  // Collapse any other expanded card first
  document.querySelectorAll('.book-card.expanded').forEach(c => collapseCard(c));
  if (!isExpanded) expandCard(card);
}

function expandCard(card) {
  card.classList.add('expanded');
  card.querySelector('.book-desc-short').style.display = 'none';
  card.querySelector('.book-desc-full').style.display  = 'block';
  card.querySelector('.tts-btn').style.display         = 'inline-flex';
}

function collapseCard(card) {
  card.classList.remove('expanded');
  card.querySelector('.book-desc-short').style.display = 'block';
  card.querySelector('.book-desc-full').style.display  = 'none';
  card.querySelector('.tts-btn').style.display         = 'none';
  // Stop any ongoing speech
  window.speechSynthesis && window.speechSynthesis.cancel();
}

function speakDescription(btn) {
  const desc = btn.closest('.book-card').dataset.desc;
  if (!desc || !window.speechSynthesis) return;

  if (window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
    btn.textContent = '🎙️';
    return;
  }

  const utter = new SpeechSynthesisUtterance(desc);
  utter.rate  = 0.95;
  utter.pitch = 1;

  // Pick the best available British female voice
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
  // Fallback: any en-GB female voice
  if (!voice) voice = voices.find(v => v.lang === 'en-GB' && /female/i.test(v.name));
  // Fallback: any en-GB voice
  if (!voice) voice = voices.find(v => v.lang === 'en-GB');

  if (voice) utter.voice = voice;

  utter.onstart = () => { btn.textContent = '⏹️'; };
  utter.onend   = () => { btn.textContent = '🎙️'; };
  utter.onerror = () => { btn.textContent = '🎙️'; };
  window.speechSynthesis.speak(utter);
}

function escHtml(str) {
  return String(str)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;')
    .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// ── Sample fallback (shown when books.csv is absent) ─────────────────────────
function getSampleBooks() {
  return [
    { title: 'The Great Gatsby',      authors: 'F. Scott Fitzgerald', categories: 'Fiction',         subGenre: 'Classics',        average_rating: '3.9', description: 'A story of the fabulously wealthy Jay Gatsby.', thumbnail: '', num_ratings: '' },
    { title: 'To Kill a Mockingbird', authors: 'Harper Lee',          categories: 'Fiction',         subGenre: 'Classics',        average_rating: '4.3', description: 'A childhood in a sleepy Southern town.',         thumbnail: '', num_ratings: '' },
    { title: '1984',                  authors: 'George Orwell',       categories: 'Science Fiction', subGenre: 'Dystopia',        average_rating: '4.2', description: 'A dystopian cautionary tale.',                   thumbnail: '', num_ratings: '' },
    { title: 'Pride and Prejudice',   authors: 'Jane Austen',         categories: 'Romance',         subGenre: 'Classics',        average_rating: '4.3', description: 'A romantic novel of manners.',                   thumbnail: '', num_ratings: '' },
    { title: 'The Hobbit',            authors: 'J.R.R. Tolkien',      categories: 'Fantasy',         subGenre: 'Adventure',       average_rating: '4.3', description: 'Adventures of hobbit Bilbo Baggins.',            thumbnail: '', num_ratings: '' },
    { title: 'Harry Potter',          authors: 'J.K. Rowling',        categories: 'Fantasy',         subGenre: 'Fiction',         average_rating: '4.5', description: 'A young boy discovers he is a wizard.',          thumbnail: '', num_ratings: '' },
    { title: 'The Alchemist',         authors: 'Paulo Coelho',        categories: 'Fiction',         subGenre: 'Self-Help',       average_rating: '3.9', description: 'A philosophical novel about following dreams.',   thumbnail: '', num_ratings: '' },
    { title: 'Dune',                  authors: 'Frank Herbert',       categories: 'Science Fiction', subGenre: 'Adventure',       average_rating: '4.2', description: 'An epic science fiction saga.',                  thumbnail: '', num_ratings: '' },
  ];
}
