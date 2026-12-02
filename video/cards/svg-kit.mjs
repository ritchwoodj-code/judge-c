// Shared SVG pieces for the Judge-C video cards and diagrams (VIDEO-DESIGN.md "Screen layout").
// Canvas 1920x1080, cream with a subtle grain, amber accent, near-black text, no gradients, no
// shadows, corner radius at most 8 px. Fonts load from video/fonts/ by family name, with sans-serif
// as the fallback when a renderer can't reach the files.

export const W = 1920;
export const H = 1080;
export const CREAM = '#fdf8ee';
export const AMBER = '#D4900A';
export const INK = '#1a1a1a';
export const MUTED = '#5a5248';
// The content area is the left 70% of the frame, clear of the captions (bottom 18%) and the webcam PiP.
export const LEFT = 96;
export const RIGHT = 1344;
export const TOP = 96;
export const BOTTOM = 860;

export const HEAD = "'Bricolage Grotesque', sans-serif";
export const BODY = "'DM Sans', sans-serif";

export const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

// Greedy word wrap on an average glyph width per em: about 0.58 for Bricolage bold, 0.52 for DM Sans.
export function wrap(text, size, maxWidth, em = 0.58) {
  const perLine = Math.max(1, Math.floor(maxWidth / (size * em)));
  const lines = [];
  let cur = '';
  for (const word of text.split(' ')) {
    if (cur && `${cur} ${word}`.length > perLine) {
      lines.push(cur);
      cur = word;
    } else cur = cur ? `${cur} ${word}` : word;
  }
  if (cur) lines.push(cur);
  return lines;
}

// One <text> element. `attrs` carries extra attributes such as data-line or data-role.
export function text(x, y, body, { size, family = BODY, weight = 400, fill = INK, anchor = 'start', attrs = '', spacing } = {}) {
  const ls = spacing ? ` letter-spacing="${spacing}"` : '';
  const ta = anchor === 'start' ? '' : ` text-anchor="${anchor}"`;
  return `<text x="${x}" y="${y}" font-family="${family}" font-size="${size}" font-weight="${weight}" fill="${fill}"${ta}${ls}${attrs ? ` ${attrs}` : ''}>${esc(body)}</text>`;
}

// The "DRAFT, numbers pending" corner tag, top right and clear of the content area and the webcam.
export function draftTag() {
  const w = 380;
  const x = W - 64 - w;
  return `<rect x="${x}" y="48" width="${w}" height="56" rx="8" fill="${CREAM}" stroke="${AMBER}" stroke-width="3"/>\n`
    + `${text(x + w / 2, 85, 'DRAFT, numbers pending', { size: 26, weight: 500, anchor: 'middle', attrs: 'data-role="draft"' })}\n`;
}

// A full 1920x1080 document around `body`, with a <desc> naming the frame's job.
export function svgDoc(desc, body) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<desc>${esc(desc)}</desc>
<style>
@font-face { font-family: 'Bricolage Grotesque'; src: url('../fonts/BricolageGrotesque.ttf'); font-display: swap; }
@font-face { font-family: 'DM Sans'; src: url('../fonts/DMSans.ttf'); font-display: swap; }
</style>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter>
<rect width="${W}" height="${H}" fill="${CREAM}"/>
<rect width="${W}" height="${H}" filter="url(#grain)" opacity="0.05"/>
${body}</svg>
`;
}

// A straight arrow from (x1, y1) to (x2, y2) with a solid head, drawn without markers so every
// renderer shows it the same way.
export function arrow(x1, y1, x2, y2, { stroke = INK, width = 4, head = 16, attrs = '' } = {}) {
  const a = Math.atan2(y2 - y1, x2 - x1);
  const bx = x2 - head * Math.cos(a);
  const by = y2 - head * Math.sin(a);
  const px = (head / 2) * Math.sin(a);
  const py = (head / 2) * Math.cos(a);
  const r = n => Math.round(n * 10) / 10;
  return `<g${attrs ? ` ${attrs}` : ''}><line x1="${r(x1)}" y1="${r(y1)}" x2="${r(bx)}" y2="${r(by)}" stroke="${stroke}" stroke-width="${width}"/>`
    + `<polygon points="${r(x2)},${r(y2)} ${r(bx + px)},${r(by - py)} ${r(bx - px)},${r(by + py)}" fill="${stroke}"/></g>\n`;
}
