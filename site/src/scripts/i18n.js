// Tiny i18n for Rediscover Ainu — en / ja / sk
// TODO(i18n-agent): fill in the ja and sk translations (and refine en copy).
// All UI strings are looked up by data-i18n="dotted.key" on elements.

export const dict = {
  en: {
    'hero.kicker': 'Hackathon · Rediscover Ainu',
    'hero.title': 'The Kappa Relief',
    'hero.lede':
      'A hand-carved kappa emerging from a single board of wood — scanned, rebuilt, and brought back to life in the browser.',
    'hero.cta_viewer': 'Explore in 3D',
    'hero.cta_carving': 'Watch it being carved',
    'viewer.title': 'The finished relief, in your hands',
    'viewer.sub': 'Drag to orbit · scroll to zoom · the model rotates on its own when idle.',
    'viewer.hint': 'Real-time 3D scan of the finished carving.',
    'carving.title': 'The carving comes alive',
    'carving.sub': '480 rendered frames of chisel work, condensed to a few seconds. Drag the scrubber or press play.',
    'gallery.title': 'Stages of the work',
    'gallery.sub': 'From a flat board to the finished relief.',
    'gallery.stage1': 'I. The board',
    'gallery.stage2': 'II. Rough shaping',
    'gallery.stage3': 'III. Relief emerging',
    'gallery.stage4': 'IV. Finished relief',
    'gallery.stage5': 'Detail, mid-carve',
    'gallery.stage6': 'Wood & debris study',
    'message.title': 'Why this matters',
    'message.placeholder': 'TODO: message copy goes here (another agent fills this).',
    'qr.title': 'Take it with you',
    'qr.placeholder': 'TODO: QR code + instructions go here (another agent fills this).',
    'collect.title': 'Collect the relief',
    'collect.placeholder': 'TODO: collect interaction goes here (another agent fills this).',
    'footer': 'Rediscover Ainu · hackathon build',
  },
  ja: {
    // TODO(i18n-agent): translate all keys
    'hero.kicker': '',
    'hero.title': '',
    'hero.lede': '',
    'hero.cta_viewer': '',
    'hero.cta_carving': '',
    'viewer.title': '',
    'viewer.sub': '',
    'viewer.hint': '',
    'carving.title': '',
    'carving.sub': '',
    'gallery.title': '',
    'gallery.sub': '',
    'gallery.stage1': '',
    'gallery.stage2': '',
    'gallery.stage3': '',
    'gallery.stage4': '',
    'gallery.stage5': '',
    'gallery.stage6': '',
    'message.title': '',
    'message.placeholder': '',
    'qr.title': '',
    'qr.placeholder': '',
    'collect.title': '',
    'collect.placeholder': '',
    'footer': '',
  },
  sk: {
    // TODO(i18n-agent): translate all keys
    'hero.kicker': '',
    'hero.title': '',
    'hero.lede': '',
    'hero.cta_viewer': '',
    'hero.cta_carving': '',
    'viewer.title': '',
    'viewer.sub': '',
    'viewer.hint': '',
    'carving.title': '',
    'carving.sub': '',
    'gallery.title': '',
    'gallery.sub': '',
    'gallery.stage1': '',
    'gallery.stage2': '',
    'gallery.stage3': '',
    'gallery.stage4': '',
    'gallery.stage5': '',
    'gallery.stage6': '',
    'message.title': '',
    'message.placeholder': '',
    'qr.title': '',
    'qr.placeholder': '',
    'collect.title': '',
    'collect.placeholder': '',
    'footer': '',
  },
};

const LANGS = ['en', 'ja', 'sk'];
const STORAGE_KEY = 'ra-lang';

function apply(lang) {
  const table = dict[lang] || dict.en;
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const key = el.dataset.i18n;
    const value = table[key];
    if (value) el.textContent = value;
    else if (lang !== 'en' && dict.en[key]) el.textContent = dict.en[key]; // fall back to English
  });
  document.documentElement.lang = lang;
  document.querySelectorAll('#lang-switch button').forEach((b) => {
    b.classList.toggle('active', b.dataset.lang === lang);
  });
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch {}
}

export function initI18n() {
  let stored = null;
  try {
    stored = localStorage.getItem(STORAGE_KEY);
  } catch {}
  apply(stored && LANGS.includes(stored) ? stored : 'en');

  const sw = document.getElementById('lang-switch');
  if (sw) {
    sw.addEventListener('click', (e) => {
      const btn = e.target.closest('button[data-lang]');
      if (btn && LANGS.includes(btn.dataset.lang)) apply(btn.dataset.lang);
    });
  }
}

if (typeof document !== 'undefined') {
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initI18n);
  else initI18n();
}
