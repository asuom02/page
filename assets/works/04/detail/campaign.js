const dialog = document.querySelector('dialog');
const preview = dialog.querySelector('img');
const caption = document.querySelector('#caption');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let requestNumber = 0;

document.querySelectorAll('.zoom').forEach(link => {
  link.addEventListener('click', async event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !dialog.showModal) return;
    event.preventDefault();
    const request = ++requestNumber;
    const thumbnail = link.querySelector('img');
    preview.alt = link.dataset.caption || thumbnail.alt;
    caption.textContent = preview.alt;
    preview.src = link.href;
    try {
      await preview.decode();
    } catch {
      if (request === requestNumber) location.assign(link.href);
      return;
    }
    if (request !== requestNumber || dialog.open) return;
    const origin = (thumbnail || link).getBoundingClientRect();
    dialog.getAnimations().forEach(animation => animation.cancel());
    dialog.showModal();
    if (reducedMotion.matches || !dialog.animate) return;
    const box = dialog.getBoundingClientRect();
    const dx = origin.left + origin.width / 2 - box.left - box.width / 2;
    const dy = origin.top + origin.height / 2 - box.top - box.height / 2;
    const scale = Math.min(.9, Math.max(.08, origin.width / box.width));
    dialog.animate([
      {transform: `translate(${dx}px, ${dy}px) scale(${scale})`, opacity: .35},
      {transform: 'none', opacity: 1}
    ], {duration: 420, easing: 'cubic-bezier(.18,.78,.2,1)'});
  });
});
dialog.querySelector('button').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {
  if (event.target === dialog) dialog.close();
});
const sheets = Array.from(document.querySelectorAll('.sheet'));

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

document.querySelectorAll('.upscale-compare').forEach(upscaleCompare => {
  function setComparisonSplit(value) {
    const split = Math.min(100, Math.max(0, Math.round(value)));
    upscaleCompare.style.setProperty('--split', split + '%');
    upscaleCompare.setAttribute('aria-valuenow', split);
    upscaleCompare.setAttribute('aria-valuetext', `원본 ${split}%, 업스케일 ${100 - split}%`);
  }
  function moveComparisonPointer(event) {
    const box = upscaleCompare.getBoundingClientRect();
    setComparisonSplit((event.clientX - box.left) / box.width * 100);
  }
  upscaleCompare.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    upscaleCompare.setPointerCapture(event.pointerId);
    moveComparisonPointer(event);
  });
  upscaleCompare.addEventListener('pointermove', event => {
    if (upscaleCompare.hasPointerCapture(event.pointerId)) moveComparisonPointer(event);
  });
  upscaleCompare.addEventListener('keydown', event => {
    const split = Number(upscaleCompare.getAttribute('aria-valuenow'));
    const positions = {ArrowLeft: split - 5, ArrowRight: split + 5, Home: 0, End: 100};
    if (!Object.hasOwn(positions, event.key)) return;
    event.preventDefault();
    setComparisonSplit(positions[event.key]);
  });
});
