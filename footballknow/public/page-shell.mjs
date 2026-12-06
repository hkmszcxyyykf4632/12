export const main = document.querySelector('#main');
export const esc = value => String(value ?? '').replace(/[&<>"']/g, ch => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[ch]));

export function pageHeading(title, subtitle, extra = '') {
  return `<div class="page-heading"><div><h1>${title}</h1><p class="lede">${subtitle}</p></div>${extra}</div>`;
}
