import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const distDir = path.join(root, 'dist');
const publicDir = path.join(root, 'public');
const SITE = 'https://plafonpvcsolo.com';
const TODAY = new Date().toISOString().slice(0, 10);

// Load legacy redirect slugs so they are never included in sitemaps
const legacyFile = fs.readFileSync(path.join(root, 'src', 'data', 'legacy-redirects.ts'), 'utf8');
const jsonMatch = legacyFile.match(/=\s*(\{[\s\S]*\});\s*$/);
if (!jsonMatch) throw new Error('Could not parse legacy-redirects.ts');
const legacySlugs = new Set(Object.keys(JSON.parse(jsonMatch[1])).map((s) => `/${s}/`));

const EXCLUDED_EXACT = new Set(['/e-katalog/', '/plafon-pvc-tellofon/']);

// Exclude portfolio pages marked isIndexable: false (noindex, follow)
const portfolioData = JSON.parse(
  fs.readFileSync(path.join(root, 'src', 'data', 'portfolio-clustered.json'), 'utf8')
);
const noindexPortfolio = new Set(
  portfolioData
    .filter((p) => p.isIndexable === false)
    .map((p) => `/portofolio/${p.slug}/`)
);

function walkDist(dir, routes = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walkDist(full, routes);
    } else if (entry.name === 'index.html') {
      const rel = path.relative(distDir, dir).replace(/\\/g, '/');
      routes.push(rel === '' ? '/' : `/${rel}/`);
    }
  }
  return routes;
}

const allRoutes = walkDist(distDir);

const corePriority = new Map([
  ['/', ['weekly', '1.0']],
  ['/katalog/', ['weekly', '0.9']],
  ['/produk/', ['weekly', '0.9']],
  ['/portofolio/', ['daily', '0.9']],
  ['/proyek/', ['weekly', '0.8']],
  ['/layanan/', ['monthly', '0.8']],
  ['/galeri/', ['weekly', '0.8']],
  ['/kalkulator/', ['monthly', '0.8']],
  ['/tentang-kami/', ['monthly', '0.8']],
  ['/brand/', ['monthly', '0.8']],
  ['/kontak/', ['monthly', '0.8']],
  ['/blog/', ['daily', '0.8']],
]);

const mainUrls = [];
const articleUrls = [];

for (const route of allRoutes) {
  if (EXCLUDED_EXACT.has(route) || legacySlugs.has(route) || noindexPortfolio.has(route)) continue;
  if (/^\/blog\/\d+\/$/.test(route)) continue;

  if (route.startsWith('/blog/') && route !== '/blog/') {
    articleUrls.push({ loc: `${SITE}${route}`, lastmod: TODAY, changefreq: 'weekly', priority: '0.8' });
    continue;
  }

  let changefreq = 'monthly';
  let priority = '0.7';
  if (corePriority.has(route)) {
    [changefreq, priority] = corePriority.get(route);
  } else if (route.startsWith('/produk/')) {
    changefreq = 'weekly';
    priority = '0.85';
  } else if (route.startsWith('/galeri/')) {
    changefreq = 'monthly';
    priority = '0.75';
  } else if (route.startsWith('/portofolio/')) {
    changefreq = 'monthly';
    priority = '0.7';
  }

  mainUrls.push({ loc: `${SITE}${route}`, lastmod: TODAY, changefreq, priority });
}

mainUrls.sort((a, b) => Number(b.priority) - Number(a.priority) || a.loc.localeCompare(b.loc));
articleUrls.sort((a, b) => a.loc.localeCompare(b.loc));

const renderXml = (items) =>
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n` +
  items
    .map(
      (u) =>
        `  <url>\n    <loc>${u.loc}</loc>\n    <lastmod>${u.lastmod}</lastmod>\n    <changefreq>${u.changefreq}</changefreq>\n    <priority>${u.priority}</priority>\n  </url>`
    )
    .join('\n') +
  `\n</urlset>\n`;

fs.writeFileSync(path.join(publicDir, 'sitemap.xml'), renderXml(mainUrls), 'utf8');
fs.writeFileSync(path.join(publicDir, 'sitemap-articles.xml'), renderXml(articleUrls), 'utf8');

console.log(`Synced sitemap.xml: ${mainUrls.length} URLs`);
console.log(`Synced sitemap-articles.xml: ${articleUrls.length} URLs`);
