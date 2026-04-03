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

  if (pageId === 'chat')       initChat();
  if (pageId === 'favorites')  initFavorites();
  if (pageId === 'categories') initCategories();
}

// ── Door intro sequence ───────────────────────────────────────────────────────
function runDoorSequence() {
  const scene  = document.getElementById('doorScene');
  const door   = document.querySelector('.door-panel');
  const light  = document.querySelector('.door-light');
  const maya   = document.querySelector('.door-maya');

  // Step 1 — swing the door open
  setTimeout(() => {
    door.classList.add('open');
    light.style.opacity = '1';
  }, 800);

  // Step 2 — Maya steps out
  setTimeout(() => {
    maya.style.opacity   = '1';
    maya.style.transform = 'translateX(0)';
  }, 1500);

  // Step 3 — auto enter after Maya appears
  setTimeout(() => enterShop(), 2600);
}

function enterShop() {
  const scene = document.getElementById('doorScene');
  if (scene.classList.contains('fade-out')) return;
  scene.classList.add('fade-out');
  setTimeout(() => { scene.style.display = 'none'; }, 850);
}

// ── 3D tilt on option cards ───────────────────────────────────────────────────
function initTilt() {
  document.addEventListener('mousemove', e => {
    document.querySelectorAll('.option-card').forEach(card => {
      const rect = card.getBoundingClientRect();
      const cx = rect.left + rect.width  / 2;
      const cy = rect.top  + rect.height / 2;
      const dx = (e.clientX - cx) / (rect.width  / 2);
      const dy = (e.clientY - cy) / (rect.height / 2);
      if (Math.sqrt(dx*dx + dy*dy) < 2) {
        card.style.transform = `perspective(800px) rotateY(${dx * 10}deg) rotateX(${-dy * 10}deg) translateZ(8px)`;
      }
    });
  });

  document.addEventListener('mouseleave', () => {
    document.querySelectorAll('.option-card').forEach(card => {
      card.style.transform = '';
    });
  });
}

// ── Boot ──────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  navigateTo('landing');
  runDoorSequence();
  initTilt();
});
