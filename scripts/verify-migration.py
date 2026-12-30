import json
import os
import re
import xml.etree.ElementTree as ET
import openpyxl

root = r'E:\Alfath Plafon PVC Solo\Web PlafonPVCSolo.com OK'
bw = r'E:\Alfath Plafon PVC Solo\Backup Wordpress'


def parse_sitemap(path):
    tree = ET.parse(path)
    ns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
    return [el.text.strip() for el in tree.findall('.//sm:loc', ns)]


def norm_path(u):
    u = re.sub(r'^https?://[^/]+', '', u).split('#')[0]
    if '?' in u:
        return u
    if not u.startswith('/'):
        u = '/' + u
    if not u.endswith('/') and '.' not in u.split('/')[-1]:
        u += '/'
    return u


dist_dir = os.path.join(root, 'dist')
dist_routes = set()
for dp, dn, fn in os.walk(dist_dir):
    if 'index.html' in fn:
        rel = os.path.relpath(dp, dist_dir).replace(os.sep, '/')
        dist_routes.add('/' if rel == '.' else '/' + rel + '/')

sm_main = [norm_path(u) for u in parse_sitemap(os.path.join(root, 'public', 'sitemap.xml'))]
sm_art = [norm_path(u) for u in parse_sitemap(os.path.join(root, 'public', 'sitemap-articles.xml'))]
print('sitemap.xml:', len(sm_main), 'broken:', sum(1 for u in sm_main if u not in dist_routes))
print('sitemap-articles.xml:', len(sm_art), 'broken:', sum(1 for u in sm_art if u not in dist_routes))

mig = json.load(open(os.path.join(root, 'src', 'data', 'migrated-articles.json'), encoding='utf-8'))
missing_imgs = set()
ext_imgs = 0
empty_alt = 0
for a in mig:
    if not os.path.exists(os.path.join(root, 'public', a['image'].lstrip('/'))):
        missing_imgs.add(a['image'])
    for m in re.finditer(r'src="([^"]+)"\s+alt="([^"]*)"', a['content']):
        src, alt = m.group(1), m.group(2)
        if src.startswith('http'):
            ext_imgs += 1
        if not alt.strip():
            empty_alt += 1
        if not os.path.exists(os.path.join(root, 'public', src.lstrip('/'))):
            missing_imgs.add(src)
print('migrated articles:', len(mig), 'missing_local_imgs:', len(missing_imgs), 'external_imgs:', ext_imgs, 'empty_alt:', empty_alt)

redir_map = {}
for ln in open(os.path.join(root, 'public', '_redirects'), encoding='utf-8'):
    s = ln.strip()
    if not s or s.startswith('#'):
        continue
    p = s.split()
    if len(p) >= 2:
        redir_map[norm_path(p[0])] = p[1]


def read_gsc_urls(fname, sheet_name):
    wb = openpyxl.load_workbook(os.path.join(bw, fname), read_only=True)
    ws = wb[sheet_name]
    return [str(row[0]).strip() for i, row in enumerate(ws.iter_rows(values_only=True)) if i > 0 and row and row[0]]


gsc_all = set(
    norm_path(u)
    for u in read_gsc_urls('plafonpvcsolo.com-Coverage-Valid-2026-12-28.xlsx', 'Tabel')
    + read_gsc_urls('plafonpvcsolo.com-Performance-on-Search-2026-12-28.xlsx', 'Halaman')
)
print(
    'GSC total:', len(gsc_all),
    'in_dist:', sum(1 for u in gsc_all if u in dist_routes),
    'in_redir:', sum(1 for u in gsc_all if u not in dist_routes and u in redir_map),
    'MISSING:', sum(1 for u in gsc_all if u not in dist_routes and u not in redir_map),
)
