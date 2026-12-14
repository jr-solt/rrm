// Builds the paper PDFs in docs/ from a Claude Docs HTML export: display math (<pre><code class="language-latex">)
// typeset with KaTeX, inline N_on / 2^N / x^{…} as sub/superscripts, figures taken from the doc's own PDF export
// (pdfimages -png doc.pdf imgdir/i), byline mention replaced by the author name.
// Needs Node with Playwright and katex.  Run:  node docs/build_pdf.js <export.html> <imgdir> "<author>" <out.pdf>
// node build.js <in.html> <imgdir> <byline-name> <out.pdf>
const fs = require('fs'), path = require('path');
const katex = require('katex');
const { chromium } = require('playwright');
const [,, inHtml, imgDir, name, outPdf] = process.argv;
let body = fs.readFileSync(inHtml, 'utf8');
body = body.replace(/<span data-atom="mention"[^>]*>[^<]*<\/span>/g, name);
const unesc = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&');

// Inline pseudo-LaTeX in prose (N_on, 2^N, h_k^{1/(n−1)}, (1 − u)^(L_R + L_P)) → <sub>/<sup>.
const FILE = /^[\w.-]+\.(py|md|js|html|json|csv|txt|toml)$/;
function tokenAt(s, i) { let a = i, b = i; while (a > 0 && !/\s/.test(s[a - 1])) a--; while (b < s.length && !/\s/.test(s[b])) b++; return s.slice(a, b).replace(/[,.;:)]+$/, ''); }
function group(s, i) {               // returns [inner, next index] or null; s[i] is the char after _ or ^
  const open = s[i];
  if (open === '{' || open === '(') {
    const close = open === '{' ? '}' : ')'; let d = 0;
    for (let j = i; j < s.length; j++) { if (s[j] === open) d++; else if (s[j] === close && --d === 0) return [s.slice(i + 1, j), j + 1]; }
    return null;
  }
  const m = s.slice(i).match(/^[\p{L}\p{N}′]+/u);
  return m ? [m[0], i + m[0].length] : null;
}
function conv(s) {
  let out = '', i = 0;
  while (i < s.length) {
    const c = s[i];
    if ((c === '_' || c === '^') && i > 0 && !/\s/.test(s[i - 1]) && !FILE.test(tokenAt(s, i))) {
      const g = group(s, i + 1);
      if (g) { const t = c === '_' ? 'sub' : 'sup'; out += `<${t}>${conv(g[0])}</${t}>`; i = g[1]; nInline++; continue; }
    }
    out += c; i++;
  }
  return out;
}
let nInline = 0;
{
  const parts = body.split(/(<[^>]+>)/); let skip = 0;
  for (let k = 0; k < parts.length; k++) {
    const p = parts[k];
    if (p.startsWith('<')) { if (/^<(pre|code)[\s>]/.test(p)) skip++; else if (/^<\/(pre|code)>/.test(p)) skip--; continue; }
    if (!skip) parts[k] = conv(p);
  }
  body = parts.join('');
}
let nMath = 0, errs = [];
body = body.replace(/<pre><code class="language-latex">([\s\S]*?)<\/code><\/pre>/g, (_, tex) => {
  nMath++;
  try { return '<div class="eq">' + katex.renderToString(unesc(tex), { displayMode: true, throwOnError: true }) + '</div>'; }
  catch (e) { errs.push(e.message); return '<div class="eq">' + katex.renderToString(unesc(tex), { displayMode: true, throwOnError: false }) + '</div>'; }
});
let i = 0;
body = body.replace(/<img src="blob\/[^"]+"/g, () => {
  const f = path.join(imgDir, `i-${String(i++).padStart(3, '0')}.png`);
  return `<img src="data:image/png;base64,${fs.readFileSync(f).toString('base64')}"`;
});
body = body.replace(/<time[^>]*datetime="(\d{4})-(\d{2})-(\d{2})"[^>]*>[^<]*<\/time>/g, (_, y, m, d) =>
  new Date(Date.UTC(+y, +m - 1, +d)).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }));
const css = fs.readFileSync(require.resolve('katex/dist/katex.min.css'), 'utf8')
  .replace(/url\(fonts\//g, 'url(file://' + path.dirname(require.resolve('katex/dist/katex.min.css')) + '/fonts/');
const title = (body.match(/<h1[^>]*>([\s\S]*?)<\/h1>/) || [, ''])[1].replace(/<[^>]+>/g, '');
const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${title}</title><style>${css}
  @page { size: A4; margin: 22mm 20mm 22mm 20mm; }
  body { font-family: 'Latin Modern Roman', 'CMU Serif', 'DejaVu Serif', Georgia, serif; font-size: 10.5pt; line-height: 1.45; color: #111; }
  h1 { font-size: 20pt; line-height: 1.2; margin: 0 0 4pt; }
  h1 + h2 { font-size: 13pt; font-weight: normal; font-style: italic; margin-top: 0; }
  h2 { font-size: 13.5pt; margin: 18pt 0 6pt; break-after: avoid; }
  h3 { font-size: 11.5pt; margin: 14pt 0 4pt; break-after: avoid; }
  p, li { text-align: justify; hyphens: auto; } p { margin: 0 0 7pt; }
  .eq { margin: 6pt 0 10pt; break-inside: avoid; overflow-x: hidden; } .katex-display { margin: 0; } .katex { font-size: 1.08em; }
  img { display: block; max-width: 100%; max-height: 225mm; margin: 8pt auto; break-inside: avoid; }
  table { border-collapse: collapse; margin: 8pt 0 12pt; font-size: 9pt; width: 100%; break-inside: auto; }
  th, td { border-bottom: 0.5pt solid #bbb; padding: 3pt 5pt; text-align: left; vertical-align: top; }
  thead th { border-bottom: 1pt solid #333; } tr { break-inside: avoid; }
  sub, sup { font-size: 0.72em; line-height: 0; } sub sub, sup sup, sup sub, sub sup { font-size: 0.85em; }
  code { font-family: 'DejaVu Sans Mono', monospace; font-size: 0.88em; }
  a { color: #1a4d8f; text-decoration: none; }
</style></head><body>${body}</body></html>`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 642, height: 900 } });   // A4 text width: 210 − 2×20 mm
  const tmp = outPdf.replace(/\.pdf$/, '.html');
  fs.writeFileSync(tmp, html);
  await p.goto('file://' + path.resolve(tmp));
  await p.evaluate(() => document.fonts.ready);
  const shrunk = await p.evaluate(() => [...document.querySelectorAll('.eq')].filter(e => e.scrollWidth > e.clientWidth + 1)
    .map(e => { const k = e.clientWidth / e.scrollWidth * 0.98; e.style.fontSize = (k * 100).toFixed(1) + '%'; return k.toFixed(2); }));
  console.log('shrunk equations:', shrunk);
  await p.pdf({ path: outPdf, format: 'A4', printBackground: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8pt;width:100%;text-align:center;color:#666"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
    margin: { top: '20mm', bottom: '20mm', left: '20mm', right: '20mm' } });
  await b.close();
  console.log(outPdf, 'math blocks:', nMath, 'images:', i, 'inline sub/sup:', nInline, 'katex errors:', errs.length, errs.slice(0, 3));
})();
