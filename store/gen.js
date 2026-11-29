const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const src = (f) => 'data:image/png;base64,' + fs.readFileSync(path.resolve(__dirname, '../assets/screenshots', f)).toString('base64');
const font = `<link href="https://fonts.googleapis.com/css2?family=Inter:wght@600;700;800&display=swap" rel="stylesheet">`;
const logo = (ring, pulse) => `<svg viewBox="0 0 100 100" fill="none"><circle cx="50" cy="50" r="34" stroke="${ring}" stroke-width="9" stroke-linecap="round" stroke-dasharray="168 46" transform="rotate(-90 50 50)"/><path d="M28 52 L38 52 L44 38 L52 66 L58 46 L63 52 L72 52" stroke="${pulse}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const base = `*{margin:0;box-sizing:border-box}body{font-family:Inter,sans-serif;overflow:hidden}`;
const phone = (img, h) => `<div style="display:inline-block;border-radius:${h*0.075}px;padding:${h*0.016}px;background:#0d0d12;box-shadow:0 40px 80px -20px rgba(0,0,0,.45)"><img src="${src(img)}" style="display:block;height:${h}px;border-radius:${h*0.06}px"></div>`;

const screens = [
  ['01-home', 'home-light.png', 'All your habits.', 'One glance.', ['#5B5BD6','#8B5CF6']],
  ['02-record', 'activity-record.png', 'Log anything', 'with one tap.', ['#0D9488','#0E7C7B']],
  ['03-stats', 'activity-stats.png', 'See your patterns', 'in clear charts.', ['#0284C7','#5B5BD6']],
  ['04-history', 'activity-history.png', 'Every record,', 'neatly organised.', ['#EC4899','#8B5CF6']],
  ['05-widgets', 'widgets.png', 'Record straight from', 'your home screen.', ['#F97316','#E5576B']],
  ['06-dark', 'home-dark.png', 'Beautiful in', 'light and dark.', ['#1E1E5A','#3A2A86']],
  ['07-add-entry', 'add-entry-sheet.png', 'Forgot to log?', 'Add it later.', ['#059669','#0D9488']],
];

(async () => {
  const b = await chromium.launch();
  const render = async (html, w, h, out) => {
    const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    await p.setContent(html, { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: out, omitBackground: false });
    await p.close();
  };

  // App icon 512x512 (full square; Play applies the mask)
  await render(`<style>${base}body{width:512px;height:512px;background:#fff;display:grid;place-items:center}svg{width:400px;height:400px}</style>${logo('#FF5A36','#101828')}`, 512, 512, 'icon-512.png');

  // Feature graphic 1024x500
  await render(`${font}<style>${base}
    body{width:1024px;height:500px;background:linear-gradient(120deg,#5B5BD6 0%,#8B5CF6 50%,#EC4899 100%);color:#fff;position:relative}
    .glow{position:absolute;inset:0;background:radial-gradient(circle at 15% 10%,rgba(255,255,255,.25),transparent 45%)}
    .copy{position:absolute;left:70px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;width:520px}
    .row{display:flex;align-items:center;gap:18px;margin-bottom:26px}.row svg{width:78px;height:78px;background:#fff;border-radius:22px;padding:8px}
    .name{font-size:40px;font-weight:800;letter-spacing:-.02em}
    h1{font-size:58px;font-weight:800;line-height:1.05;letter-spacing:-.03em}
    p{margin-top:18px;font-size:23px;font-weight:600;opacity:.9}
    .ph{position:absolute;right:70px;top:46px;transform:rotate(6deg)}</style>
    <div class="glow"></div>
    <div class="copy"><div class="row">${logo('#FF5A36','#101828')}<span class="name">Activity Tracker</span></div>
    <h1>Log anything<br>with one tap.</h1><p>Counts · Charts · Streaks · Widgets</p></div>
    <div class="ph">${phone('home-light.png', 560)}</div>`, 1024, 500, 'feature-graphic-1024x500.png');

  // Phone screenshots 1080x1920
  for (const [name, img, l1, l2, [c1, c2]] of screens) {
    const isWidget = img === 'widgets.png';
    const visual = isWidget
      ? `<img src="${src(img)}" style="width:960px;border-radius:44px;box-shadow:0 40px 80px -20px rgba(0,0,0,.5)">`
      : phone(img, 1380);
    await render(`${font}<style>${base}
      body{width:1080px;height:1920px;background:linear-gradient(160deg,${c1},${c2});color:#fff;position:relative}
      .glow{position:absolute;inset:0;background:radial-gradient(circle at 80% 0%,rgba(255,255,255,.22),transparent 45%)}
      h1{position:absolute;top:110px;left:0;right:0;text-align:center;font-size:84px;font-weight:800;line-height:1.1;letter-spacing:-.03em}
      .v{position:absolute;left:0;right:0;top:${isWidget ? 520 : 400}px;display:flex;justify-content:center}</style>
      <div class="glow"></div><h1>${l1}<br>${l2}</h1><div class="v">${visual}</div>`, 1080, 1920, `screenshot-${name}.png`);
  }
  await b.close();
})();
