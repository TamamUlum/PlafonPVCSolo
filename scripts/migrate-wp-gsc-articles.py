import html
import json
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET

root = r'E:\Alfath Plafon PVC Solo\Web PlafonPVCSolo.com OK'
wp_xml = r'E:\Alfath Plafon PVC Solo\5. Backup Wordpress\plafonpvcsolo.WordPress.2026-11-10.xml'

# 1. Load existing articles slugs to avoid duplicates
articles_ts_path = os.path.join(root, 'src', 'data', 'articles.ts')
articles_ts_txt = open(articles_ts_path, encoding='utf-8').read()
existing_slugs = set(re.findall(r'"slug":\s*"([^"]+)"', articles_ts_txt))
print('Existing articles.ts slugs:', len(existing_slugs))

# 2. Load legacy-redirects slugs (904 GSC URLs)
legacy_path = os.path.join(root, 'src', 'data', 'legacy-redirects.ts')
legacy_txt = open(legacy_path, encoding='utf-8').read()
legacy_map = json.loads(re.search(r'=\s*(\{[\s\S]*\});\s*$', legacy_txt).group(1))
target_slugs = set(legacy_map.keys()) - existing_slugs
print('Target GSC slugs to check in XML:', len(target_slugs))

# 3. Index local WebP images in public/images/blog/
blog_img_dir = os.path.join(root, 'public', 'images', 'blog')
all_blog_imgs = sorted([
    f'/images/blog/{f}'
    for f in os.listdir(blog_img_dir)
    if f.lower().endswith('.webp')
    and 'apc_' not in f.lower()
    and 'chatgpt' not in f.lower()
    and 'desain tanpa judul' not in f.lower()
])


def bucket_imgs(keywords):
    res = [p for p in all_blog_imgs if any(k in p.lower() for k in keywords)]
    return res if res else all_blog_imgs[:40]


img_buckets = {
    'gypsum': bucket_imgs(['gypsum', 'partisi', 'hollow']),
    'grc': bucket_imgs(['grc', 'lisplang', 'krawangan', 'dinding']),
    'baja-ringan': bucket_imgs(['baja-ringan', 'kanopi', 'atap', 'galvalum', 'truss']),
    'kitchen-interior': bucket_imgs(['kitchen', 'interior', 'wall-panel', 'wpc', 'moulding', 'desain']),
    'plafon-pvc': bucket_imgs(['plafon-pvc', 'plafon', 'lamiwood', 'golden', 'indoking', 'sakura', 'tellofon']),
}
print('Image bucket sizes:', {k: len(v) for k, v in img_buckets.items()})


def pick_topic(slug, title):
    s = (slug + ' ' + title).lower()
    if 'gypsum' in s:
        return 'gypsum'
    if 'grc' in s:
        return 'grc'
    if 'baja-ringan' in s or 'galvalum' in s or 'kanopi' in s or 'atap' in s:
        return 'baja-ringan'
    if (
        'kitchen' in s
        or 'interior' in s
        or 'dapur' in s
        or 'furniture' in s
        or 'wallpaper' in s
        or 'wpc' in s
        or 'wall-panel' in s
        or 'moulding' in s
    ):
        return 'kitchen-interior'
    return 'plafon-pvc'


def map_category(topic, slug, title):
    s = (slug + ' ' + title).lower()
    if 'harga' in s or 'biaya' in s or 'promo' in s or 'murah' in s:
        return 'Harga & Pengadaan'
    if 'perbandingan' in s or 'beda' in s or 'vs' in s:
        return 'Perbandingan'
    if topic == 'gypsum':
        return 'Gypsum & Partisi'
    if topic == 'grc':
        return 'GRC & Fasad'
    if topic == 'baja-ringan':
        return 'Baja Ringan & Atap'
    if topic == 'kitchen-interior':
        return 'Interior & Kitchen Set'
    return 'Plafon PVC'


def slugify_id(text):
    t = re.sub(r'<[^>]+>', '', html.unescape(text)).lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t[:60] or 'bagian'


def format_date_id(pub_date):
    m = re.search(r'(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})', pub_date or '')
    return f'{int(m.group(1)):02d} {m.group(2)} {m.group(3)}' if m else '15 Nov 2026'


# 4. Parse XML and migrate matching posts
ns = {
    'wp': 'http://wordpress.org/export/1.2/',
    'content': 'http://purl.org/rss/1.0/modules/content/',
    'excerpt': 'http://wordpress.org/export/1.2/excerpt/',
}
tree = ET.parse(wp_xml)
migrated = []
migrated_slugs = set()

for it in tree.findall('.//item'):
    pt = it.findtext('wp:post_type', default='', namespaces=ns)
    pn = it.findtext('wp:post_name', default='', namespaces=ns)
    if pt != 'post' or pn not in target_slugs or pn in migrated_slugs:
        continue

    raw_title = html.unescape(it.findtext('title', default='') or pn.replace('-', ' ').title()).strip()
    raw_body = it.findtext('content:encoded', default='', namespaces=ns) or ''
    if not raw_body.strip():
        continue

    topic = pick_topic(pn, raw_title)
    bucket = img_buckets[topic]
    base_idx = sum(ord(c) for c in pn) % len(bucket)
    hero_img = bucket[base_idx]

    # Clean WP comments & scripts
    body = re.sub(r'<!--[\s\S]*?-->', '', raw_body)
    body = re.sub(r'<script[\s\S]*?</script>', '', body, flags=re.I)

    # Rewrite internal plafonpvcsolo.com links to relative paths
    body = re.sub(r'https?://(?:www\.)?plafonpvcsolo\.com(/[^"\'\s<>]*)', r'\1', body)

    # Track headings for TOC and ensure id attributes
    toc = []
    seen_ids = set()

    def repl_heading(m):
        tag = m.group(1).lower()
        attrs = m.group(2)
        inner = m.group(3)
        plain = re.sub(r'<[^>]+>', '', html.unescape(inner)).strip()
        if not plain:
            return m.group(0)
        id_m = re.search(r'id=["\']([^"\']+)["\']', attrs)
        hid = id_m.group(1) if id_m else slugify_id(plain)
        while hid in seen_ids:
            hid = f'{hid}-{len(seen_ids) + 1}'
        seen_ids.add(hid)
        level = 2 if tag == 'h2' else 3
        toc.append({'id': hid, 'text': plain, 'level': level})
        if id_m:
            return f'<{tag}{attrs}>{inner}</{tag}>'
        return f'<{tag} id="{hid}"{attrs}>{inner}</{tag}>'

    body = re.sub(r'<(h[23])([^>]*)>([\s\S]*?)</\1>', repl_heading, body, flags=re.I)

    # Replace <figure>...</figure> and standalone <img> with standardized local WebP <figure>
    fig_counter = [0]

    def make_figure(section_label):
        fig_counter[0] += 1
        img_src = bucket[(base_idx + fig_counter[0]) % len(bucket)]
        safe_alt = html.escape(
            f'Dokumentasi {section_label} - {raw_title} oleh Griya Alfath Solo Raya',
            quote=True,
        )
        safe_cap = html.escape(
            f'Dokumentasi material dan pengerjaan {raw_title} oleh tim profesional Griya Alfath Solo Raya.'
        )
        return (
            f'<figure class="article-figure">\n'
            f'  <img src="{img_src}" alt="{safe_alt}" loading="lazy" width="800" height="450" class="article-img" />\n'
            f'  <figcaption>{safe_cap}</figcaption>\n'
            f'</figure>'
        )

    body = re.sub(r'<figure[\s\S]*?</figure>', lambda m: make_figure(raw_title), body, flags=re.I)
    body = re.sub(r'<img[^>]*>', lambda m: make_figure(raw_title), body, flags=re.I)

    if fig_counter[0] == 0:
        fig_html = make_figure(raw_title)
        if '</p>' in body:
            body = body.replace('</p>', '</p>\n' + fig_html, 1)
        else:
            body = fig_html + '\n' + body

    wa_msg = (
        f'Halo Mas Otello Griya Alfath, saya membaca artikel "{raw_title}" di website '
        'dan ingin berkonsultasi mengenai kebutuhan material maupun jasa pemasangan di Solo Raya. Terima kasih!'
    )
    wa_enc_otello = urllib.parse.quote(
        f'Halo Mas Otello Griya Alfath, saya membaca artikel "{raw_title}". '
        'Saya ingin konsultasi mengenai pemasangan dan kebutuhan material di Solo Raya.'
    )
    wa_enc_evita = urllib.parse.quote(
        f'Halo Mbak Evita Griya Alfath, saya membaca artikel "{raw_title}". '
        'Saya ingin informasi estimasi biaya dan survei lokasi di Solo Raya.'
    )
    contact_block = f'''
<div class="article-contact-section" style="margin-top: 2.5rem; padding: 1.5rem; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px;">
  <p style="margin-bottom: 0.75rem;"><strong>Konsultasikan Kebutuhan Anda Sekarang Juga:</strong><br />
    WhatsApp: <a href="https://wa.me/6282157249454?text={wa_enc_otello}" target="_blank" rel="noopener"><strong>+6282157249454 (Mas Otello)</strong></a> / <a href="https://wa.me/6282134516288?text={wa_enc_evita}" target="_blank" rel="noopener"><strong>+6282134516288 (Mbak Evita)</strong></a>
  </p>
  <p style="margin-bottom: 0.5rem;"><strong>Kunjungi Website &amp; Katalog Resmi Kami:</strong></p>
  <ul style="margin: 0; padding-left: 1.25rem;">
    <li>Website: <a href="/kontak/">plafonpvcsolo.com</a></li>
    <li>Katalog Produk: <a href="/katalog/">Lihat Katalog Material</a></li>
    <li>Portofolio Proyek: <a href="/portofolio/">Dokumentasi Pemasangan Solo Raya</a></li>
  </ul>
</div>'''
    body = body.strip() + '\n' + contact_block

    plain_text = re.sub(r'<[^>]+>', ' ', body)
    plain_text = re.sub(r'\s+', ' ', html.unescape(plain_text)).strip()
    excerpt = plain_text[:157].rsplit(' ', 1)[0] + '...' if len(plain_text) > 160 else plain_text
    words = len(plain_text.split())
    read_time = f'{max(3, round(words / 220))} menit baca'

    migrated.append({
        'slug': pn,
        'title': raw_title,
        'date': format_date_id(it.findtext('pubDate', default='')),
        'category': map_category(topic, pn, raw_title),
        'excerpt': excerpt,
        'image': hero_img,
        'readTime': read_time,
        'author': 'Tim Teknis Griya Alfath',
        'toc': toc[:12],
        'ctaTitle': f'Konsultasi {raw_title[:55]}',
        'ctaDesc': 'Dapatkan estimasi kebutuhan material, pilihan motif terbaik, dan survei lokasi gratis di Solo Raya bersama tim Griya Alfath.',
        'ctaButtonText': 'Konsultasi Sekarang',
        'whatsappMessage': wa_msg,
        'content': body,
    })
    migrated_slugs.add(pn)

out_json = os.path.join(root, 'src', 'data', 'migrated-articles.json')
with open(out_json, 'w', encoding='utf-8') as f:
    json.dump(migrated, f, ensure_ascii=False)

updated_count = 0
for s in migrated_slugs:
    legacy_map[s] = f'/blog/{s}/'
    updated_count += 1

with open(legacy_path, 'w', encoding='utf-8') as f:
    f.write('// Auto-generated from Google Search Console Coverage & Performance exports (2026-12-28)\n')
    f.write('// Migrated posts redirect directly to /blog/{slug}/; archive/page URLs redirect to canonical hubs.\n')
    f.write('export const LEGACY_REDIRECTS: Record<string, string> = ')
    f.write(json.dumps(legacy_map, indent=2, ensure_ascii=False))
    f.write(';\n')

print('Migrated articles written:', len(migrated), 'JSON size MB:', round(os.path.getsize(out_json) / 1048576, 2))
print('Updated legacy-redirects.ts entries -> /blog/{slug}/:', updated_count)
