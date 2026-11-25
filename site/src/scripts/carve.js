// "Carving comes alive" — flips through the 120-frame JPEG sequence
// (public/frames/fXXXX.jpg) with a scrubber + play/pause.
const STAGE = document.getElementById('carve-stage');
const PLAY_BTN = document.getElementById('carve-play');
const SCRUBBER = document.getElementById('carve-scrubber');
const FRAME_NUM = document.getElementById('carve-frame-num');

if (STAGE && PLAY_BTN && SCRUBBER && FRAME_NUM) {
  const FRAMES = 120;
  const FPS = 18;
  const imgEls = [];

  // preload all frames as stacked <img>, only one visible at a time
  for (let i = 0; i < FRAMES; i++) {
    // frame files were sampled every 4th of the original 480: f0001, f0005, ...
    const srcNum = 1 + i * 4;
    const name = 'f' + String(srcNum).padStart(4, '0') + '.jpg';
    const img = new Image();
    img.src = '/frames/' + name;
    img.alt = '';
    img.decoding = 'async';
    img.loading = i < 6 ? 'eager' : 'lazy';
    img.className = 'carve-frame';
    if (i > 0) img.style.visibility = 'hidden';
    STAGE.appendChild(img);
    imgEls.push(img);
  }

  let current = 0;
  let playing = false;
  let rafId = null;
  let lastT = 0;
  let acc = 0;

  function show(i) {
    if (i === current) return;
    imgEls[current].style.visibility = 'hidden';
    imgEls[i].style.visibility = 'visible';
    current = i;
    FRAME_NUM.textContent = String(i);
    if (Number(SCRUBBER.value) !== i) SCRUBBER.value = String(i);
  }

  function step(t) {
    if (!playing) return;
    if (!lastT) lastT = t;
    acc += (t - lastT) / 1000;
    lastT = t;
    while (acc > 1 / FPS) {
      acc -= 1 / FPS;
      const next = (current + 1) % FRAMES;
      show(next);
      if (next === 0) {
        // loop back seamlessly
      }
    }
    rafId = requestAnimationFrame(step);
  }

  function setPlaying(p) {
    playing = p;
    PLAY_BTN.textContent = p ? '❚❚' : '▶';
    PLAY_BTN.setAttribute('aria-pressed', String(p));
    if (p) {
      lastT = 0;
      acc = 0;
      rafId = requestAnimationFrame(step);
    } else if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  PLAY_BTN.addEventListener('click', () => setPlaying(!playing));

  SCRUBBER.addEventListener('input', () => {
    if (playing) setPlaying(false);
    show(Number(SCRUBBER.value));
  });

  // pause when the section scrolls far out of view to save cycles
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(
      (entries) => {
        entries.forEach((en) => {
          if (!en.isIntersecting && playing) setPlaying(false);
        });
      },
      { threshold: 0.1 }
    ).observe(STAGE);
  }
}
