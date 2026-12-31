const menu = document.getElementById('menu');
const links = document.getElementById('links');
function expand(open) {
  menu.setAttribute('aria-expanded', String(open));
  menu.setAttribute('aria-label', open ? '关闭菜单' : '打开菜单');
  links.classList.toggle('closed', !open);
}
expand(false);
links.addEventListener('click', event => {
  if (event.target.closest('a')) expand(false);
});
menu.hidden = false;
menu.onclick = event => {
  const open = menu.getAttribute('aria-expanded') !== 'true';
  expand(open);
  if (open && event.detail === 0) links.querySelector('a')?.focus();
};
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    expand(false);
    menu.focus();
  }
});
document.addEventListener('click', event => {
  if (!event.target.closest('header')) expand(false);
});
matchMedia('(max-width:940px)').addEventListener('change', () => expand(false));

const theme = document.getElementById('theme');
const root = document.documentElement;
const system = matchMedia('(prefers-color-scheme: dark)');
const names = {system:'跟随系统', light:'浅色', dark:'暗色'};
const icons = {system:'system', light:'sun', dark:'moon'};
function nextMode() {
  const mode = root.dataset.theme;
  const preferred = system.matches ? 'dark' : 'light';
  return !mode ? (system.matches ? 'light' : 'dark') : mode === preferred ? 'system' : preferred;
}
function displayTheme() {
  const current = root.dataset.theme || 'system';
  // Keep browser chrome and the SVG icon in sync with explicit overrides.
  for (const entry of document.head.querySelectorAll('[data-scheme]')) {
    const scheme = entry.dataset.scheme;
    entry.media = current === 'system' ? `(prefers-color-scheme:${scheme})`
      : current === scheme ? 'all' : 'not all';
  }
  theme.title = '当前' + names[current] + '，切换到' + names[nextMode()];
  theme.setAttribute('aria-label', theme.title);
  theme.querySelectorAll('span').forEach(icon => icon.hidden = icon.dataset.icon !== icons[current]);
}
theme.onclick = () => {
  const mode = nextMode();
  if (mode === 'system') delete root.dataset.theme;
  else root.dataset.theme = mode;
  try {
    if (mode === 'system') localStorage.removeItem('mland-theme');
    else localStorage.setItem('mland-theme', mode);
  } catch { /* The current document still works without storage. */ }
  displayTheme();
};
displayTheme();
theme.hidden = false;
system.addEventListener('change', displayTheme);

const practice = document.getElementById('practice');
if (practice) {
  const boxes = Array.from(practice.querySelectorAll('input'));
  function recount() {
    const count = boxes.filter(box => box.checked).length;
    practice.querySelector('output').textContent = '已完成 ' + count + ' / ' + boxes.length + (count === boxes.length ? '　可以回看自己的笔记了。' : '');
  }
  practice.addEventListener('change', recount);
  window.addEventListener('pageshow', recount);
  recount();
}
