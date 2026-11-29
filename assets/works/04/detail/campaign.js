const dialog = document.querySelector('dialog');
const preview = dialog.querySelector('img');
const caption = document.querySelector('#caption');
document.querySelectorAll('.zoom').forEach(link => {
  link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !dialog.showModal) return;
    event.preventDefault();
    preview.src = link.href;
    preview.alt = link.dataset.caption || link.querySelector('img').alt;
    caption.textContent = preview.alt;
    dialog.showModal();
  });
});
dialog.querySelector('button').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {
  if (event.target === dialog) dialog.close();
});

const sheets = Array.from(document.querySelectorAll('.sheet'));
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let lastWheel = 0;
let turnStarted = 0;
let turning = false;
window.addEventListener('wheel', event => {
  if (dialog.open || reducedMotion.matches || event.ctrlKey || !event.deltaY ||
      Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
  const now = performance.now();
  const sameGesture = now - lastWheel < 150;
  lastWheel = now;
  if (turning && (sameGesture || now - turnStarted < 650)) {
    event.preventDefault();
    return;
  }
  turning = false;
  const current = sheets.findIndex(sheet => {
    const box = sheet.getBoundingClientRect();
    return box.top <= innerHeight / 2 && box.bottom > innerHeight / 2;
  });
  if (current < 0 || sheets[current].offsetHeight > innerHeight + 1) return;
  const next = sheets[current + Math.sign(event.deltaY)];
  if (!next) return;
  event.preventDefault();
  turning = true;
  turnStarted = now;
  next.scrollIntoView({behavior: 'smooth', block: 'start'});
}, {passive: false});
