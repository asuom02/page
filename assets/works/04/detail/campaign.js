const links = Array.from(document.querySelectorAll('.selector a'));
const episodes = links.map(link => document.querySelector(link.hash));
const videos = episodes.map(episode => episode.querySelector('video'));

function showEpisode(selected) {
  episodes.forEach((episode, i) => {
    episode.hidden = i !== selected;
    if (episode.hidden) {
      videos[i].pause();
      links[i].removeAttribute('aria-current');
    } else {
      links[i].setAttribute('aria-current', 'true');
    }
  });
}

function episodeFromHash() {
  return episodes.findIndex(episode => '#' + episode.id === location.hash);
}

showEpisode(Math.max(0, episodeFromHash()));
window.addEventListener('hashchange', () => {
  const index = episodeFromHash();
  if (index >= 0) showEpisode(index);
});

links.forEach((link, index) => {
  link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    showEpisode(index);
    history.replaceState(null, '', link.hash);
  });
});

videos.forEach((video, index) => {
  video.addEventListener('ended', () => {
    if (document.hidden || episodes[index].hidden) return;
    const box = video.getBoundingClientRect();
    if (box.bottom <= 0 || box.top >= window.innerHeight) return;
    const next = (index + 1) % videos.length;
    showEpisode(next);
    history.replaceState(null, '', links[next].hash);
    videos[next].currentTime = 0;
    videos[next].play().catch(() => {});
  });
});

const dialog = document.querySelector('dialog');
const preview = dialog.querySelector('img');
const caption = document.querySelector('#caption');
document.querySelectorAll('.zoom').forEach(link => {
  link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !dialog.showModal) return;
    event.preventDefault();
    preview.src = link.href;
    preview.alt = link.querySelector('img').alt;
    caption.textContent = preview.alt;
    dialog.showModal();
  });
});
dialog.querySelector('button').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {
  if (event.target === dialog) dialog.close();
});
