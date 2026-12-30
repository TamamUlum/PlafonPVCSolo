import json
import os
import re

root = r'E:\Alfath Plafon PVC Solo\Web PlafonPVCSolo.com OK'
mig_path = os.path.join(root, 'src', 'data', 'migrated-articles.json')
mig = json.load(open(mig_path, encoding='utf-8'))

REPLACEMENTS = [
    (r'\bsangat krusial\b', 'sangat penting'),
    (r'\bperan krusial\b', 'peran penting'),
    (r'\bkrusial\b', 'penting'),
    (r'\bmemainkan peran penting\b', 'berperan penting'),
    (r'\bmengubah permainan\b', 'memberi perbedaan besar'),
    (r'\btak dapat dipungkiri(?: lagi)?(?: bahwa)?,?\s*', ''),
    (r'\btidak dapat dipungkiri(?: lagi)?(?: bahwa)?,?\s*', ''),
    (r'\bdi era modern ini\b', 'saat ini'),
    (r'\bdi era modern\b', 'pada bangunan masa kini'),
    (r'\bmari kita bedah\b', 'berikut penjelasan'),
    (r'\bmari kita bahas\b', 'berikut pembahasan'),
    (r'\bmari kita simak\b', 'berikut rinciannya'),
    (r'\bmari kita telusuri\b', 'berikut uraiannya'),
    (r'\bmari kita lihat\b', 'perhatikan'),
    (r'\bsebagai penutup,?\s*', 'Sebagai ringkasan '),
    (r'\bsecara keseluruhan,\s*', 'Pada praktiknya, '),
    (r'\bsecara keseluruhan\b', 'secara umum'),
    (r'\bdapat disimpulkan bahwa\b', 'hasilnya menunjukkan bahwa'),
    (r'\bsebelum melangkah lebih jauh,\s*', ''),
]


def clean_prose_chunk(chunk):
    chunk = chunk.replace('&mdash;', ', ').replace('—', ', ')
    chunk = re.sub(r'\s+,', ',', chunk)
    chunk = re.sub(r',\s*,', ',', chunk)
    for pat, rep in REPLACEMENTS:
        chunk = re.sub(pat, rep, chunk, flags=re.I)
    chunk = re.sub(r'[ ]{2,}', ' ', chunk)
    return chunk


def humanize_html(text):
    text = re.sub(
        r'\btidak hanya ((?:(?!<\/?(?:p|h[1-6]|li|div|figure|table)\b).){2,90}?),?\s+(?:tetapi|melainkan|namun) juga\b',
        r'\1 sekaligus',
        text,
        flags=re.I,
    )
    text = re.sub(
        r'\bbukan hanya ((?:(?!<\/?(?:p|h[1-6]|li|div|figure|table)\b).){2,90}?),?\s+(?:melainkan|tetapi)(?: juga)?\b',
        r'\1 sekaligus',
        text,
        flags=re.I,
    )
    parts = re.split(r'(<[^>]+>)', text)
    for i in range(0, len(parts), 2):
        parts[i] = clean_prose_chunk(parts[i])
    return ''.join(parts)


for a in mig:
    a['content'] = humanize_html(a['content'])
    a['excerpt'] = clean_prose_chunk(a['excerpt'])

with open(mig_path, 'w', encoding='utf-8') as f:
    json.dump(mig, f, ensure_ascii=False)

print(f'Cleaned {len(mig)} migrated articles.')
