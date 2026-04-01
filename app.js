/**
 * app.js — Page routing and initialization
 */

function navigateTo(pageId) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const target = document.getElementById(pageId);
  if (target) {
    target.classList.add('active');
    window.scrollTo(0, 0);
  }

  // Initialize page-specific state
  if (pageId === 'chat') initChat();
  if (pageId === 'favorites') initFavorites();
  if (pageId === 'categories') initCategories();
}

// Start on landing
document.addEventListener('DOMContentLoaded', () => {
  navigateTo('landing');
});
