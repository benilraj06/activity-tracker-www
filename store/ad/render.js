// Renders ad.html frame by frame and encodes ad.mp4 (1080x1920, 30fps, H.264).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const FPS = 30, DUR = 19.0;
const shots = path.resolve(__dirname, '../../assets/screenshots');
const img = f => 'data:image/png;base64,' + fs.readFileSync(path.join(shots, f)).toString('base64');
(async () => {
  let html = fs.readFileSync(path.join(__dirname, 'ad.html'), 'utf8')
    .replace('IMG_record', img('activity-record.png')).replace('IMG_stats', img('activity-stats.png'))
    .replace('IMG_widgets', img('widgets.png')).replace('IMG_dark', img('home-dark.png'));
  const out = process.argv[2] || path.join(__dirname, 'frames');
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await p.setContent(html, { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  const n = Math.round(FPS * DUR);
  for (let f = 0; f < n; f++) {
    await p.evaluate(t => render(t), f / FPS);
    await p.screenshot({ path: path.join(out, `f${String(f).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 95 });
  }
  await b.close();
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(out, 'f%04d.jpg'),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
    path.join(__dirname, 'activity-tracker-ad-silent.mp4')]);
  // Synthesise the soundtrack and mux it in, normalised to -14 LUFS for Instagram.
  const wav = path.join(__dirname, 'music.wav');
  execFileSync('python3', [path.join(__dirname, 'music.py'), wav]);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', path.join(__dirname, 'activity-tracker-ad-silent.mp4'), '-i', wav,
    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k',
    '-ar', '44100', '-shortest', '-movflags', '+faststart', path.join(__dirname, 'activity-tracker-ad.mp4')]);
  console.log('done', n, 'frames');
})();
