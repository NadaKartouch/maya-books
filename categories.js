/**
 * categories.js — Browse books by genre/mood category
 */

let activeCategory = null;

const CATEGORIES = [
  { name: 'Fiction',         icon: '📖' },
  { name: 'Mystery',         icon: '🔍' },
  { name: 'Romance',         icon: '💕' },
  { name: 'Science Fiction', icon: '🚀' },
  { name: 'Fantasy',         icon: '🧙' },
  { name: 'Classics',        icon: '🏛️' },
  { name: 'Biography',       icon: '👤' },
  { name: 'History',         icon: '📜' },
  { name: 'Self-Help',       icon: '🌱' },
  { name: 'Horror',          icon: '👻' },
  { name: 'Adventure',       icon: '⚓' },
  { name: 'Poetry',          icon: '🌸' },
];

function initCategories() {
  activeCategory = null;
  const grid = document.getElementById('categoriesGrid');
  grid.innerHTML = CATEGORIES.map(c => `
    <button class="category-card" onclick="selectCategory('${c.name}')" id="cat-${c.name.replace(/\s/g,'-')}">
      <span class="cat-icon">${c.icon}</span>
      <span class="cat-name">${c.name}</span>
    </button>`).join('');
  document.getElementById('catRecommendations').innerHTML = '';
}

async function selectCategory(name) {
  // Toggle active state
  if (activeCategory) {
    const prev = document.getElementById(`cat-${activeCategory.replace(/\s/g,'-')}`);
    if (prev) prev.classList.remove('active');
  }
  activeCategory = name;
  const card = document.getElementById(`cat-${name.replace(/\s/g,'-')}`);
  if (card) card.classList.add('active');

  const recArea = document.getElementById('catRecommendations');
  recArea.innerHTML = '<p class="loading">Browsing the shelves</p>';

  await loadBooks();
  const books = getByCategory(name, 12);
  const cat = CATEGORIES.find(c => c.name === name);
  renderBooks(books, 'catRecommendations', `${cat ? cat.icon : ''} ${name}`);
}
