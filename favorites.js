/**
 * favorites.js — Recommend based on user's favorite books
 */

let selectedFavorites = [];
let searchTimeout = null;

function searchFavorites() {
  const query = document.getElementById('favInput').value.trim();
  const sugBox = document.getElementById('favSuggestions');

  if (query.length < 2) { sugBox.innerHTML = ''; return; }

  clearTimeout(searchTimeout);
  searchTimeout = setTimeout(async () => {
    await loadBooks();
    const results = searchByTitle(query, 8);
    if (results.length === 0) { sugBox.innerHTML = ''; return; }

    sugBox.innerHTML = results.map((b, i) => `
      <div class="fav-suggestion-item" onclick="addFavorite(${i})" data-idx="${i}">
        <div class="sug-title">${escHtml(b.title)}</div>
        <div class="sug-author">${escHtml(b.authors || '')}</div>
      </div>`).join('');

    // Store results temporarily on the DOM for retrieval
    sugBox._results = results;
  }, 250);
}

function addFavorite(idx) {
  const sugBox = document.getElementById('favSuggestions');
  const book = sugBox._results && sugBox._results[idx];
  if (!book) return;

  // Avoid duplicates
  if (selectedFavorites.some(b => b.title === book.title)) {
    sugBox.innerHTML = '';
    document.getElementById('favInput').value = '';
    return;
  }

  selectedFavorites.push(book);
  sugBox.innerHTML = '';
  document.getElementById('favInput').value = '';
  renderSelectedFavorites();
}

function removeFavorite(idx) {
  selectedFavorites.splice(idx, 1);
  renderSelectedFavorites();
}

function renderSelectedFavorites() {
  const container = document.getElementById('selectedFavorites');
  const btn = document.getElementById('favRecommendBtn');

  container.innerHTML = selectedFavorites.map((b, i) => `
    <div class="fav-tag">
      📖 ${escHtml(b.title)}
      <button onclick="removeFavorite(${i})" aria-label="Remove ${escHtml(b.title)}">×</button>
    </div>`).join('');

  btn.style.display = selectedFavorites.length > 0 ? 'inline-block' : 'none';
}

async function recommendFromFavorites() {
  if (selectedFavorites.length === 0) return;
  const recArea = document.getElementById('favRecommendations');
  recArea.innerHTML = '<p class="loading">Finding books you\'ll love</p>';

  await loadBooks();
  const books = getSimilarBooks(selectedFavorites, 8);
  const seedTitles = selectedFavorites.map(b => b.title).join(', ');
  renderBooks(books, 'favRecommendations', `Because you loved: ${seedTitles}`);
}

function initFavorites() {
  selectedFavorites = [];
  document.getElementById('favInput').value = '';
  document.getElementById('favSuggestions').innerHTML = '';
  renderSelectedFavorites();
  document.getElementById('favRecommendations').innerHTML = '';
}
