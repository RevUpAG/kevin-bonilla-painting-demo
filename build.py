#!/usr/bin/env python3
"""src.html + img/ + es.py -> index.html (English) and es/index.html (Spanish), each one self-contained.
Fails if a phone, email, anchor or service name is wrong, or if any text is missing its Spanish version in es.py."""
import base64, html, json, pathlib, re
from es import ES, KEEP, JS, ADD, RAW
here = pathlib.Path(__file__).parent
h = (here / 'src.html').read_text(encoding='utf8')

# ---- checks on the source
tels = set(re.findall(r'(?:tel|sms):(\+\d+)', h)) | {re.search(r"TEL = '(\+\d+)'", h).group(1)}
assert tels == {'+19087311216'}, tels
mails = set(re.findall(r'mailto:([\w.+-]+@[\w.-]+)', h)) | {re.search(r"MAIL = '([^']+)'", h).group(1)}
assert mails == {'kevinbo1996@gmail.com'}, mails
assert 'wa.me' not in h, 'no WhatsApp number confirmed'
assert h.count('src="img/logo.webp"') == 2 and '#mk' not in h, 'his own logo must be in header and footer'
og = re.search(r'og:image" content="[^"]+/([^"/]+)"', h).group(1)
assert (here / og).exists(), f'share image {og} missing'
assert not re.search(r'<a [^>]*href="https?://(www\.)?(kevinbonillapaintingllc\.com|thumbtack)', h), 'demo must not send visitors to the old site'
json.loads(re.search(r'ld\+json">(.*?)</script>', h, re.S).group(1))

def check(pg, name):
    ids = set(re.findall(r'\bid="([^"]+)"', pg))
    bad = [a for a in re.findall(r'href="#([^"]+)"', pg) if a not in ids]
    assert not bad, (name, bad)
    svc = set(re.findall(r'name="svc" value="([^"]+)"', pg)); cards = set(re.findall(r'data-svc="([^"]+)"', pg))
    assert cards and cards <= svc, (name, cards - svc)

# ---- Spanish: every visible text, alt, label and description goes through ES; reviews stay in their original English
KEEP = set(KEEP) | {re.sub(r'\s+', ' ', html.unescape(t)).strip() for t in re.findall(r'<(?:blockquote|q) lang="en">(.*?)</(?:blockquote|q)>', h, re.S)}
missing = {}
def tr(t):
    k = re.sub(r'\s+', ' ', html.unescape(t)).strip()
    if not re.search(r'[A-Za-z]', k) or k in KEEP: return t
    out = ES.get(k)
    if out is None: missing[k] = ''; return t
    lead, tail = re.match(r'^\s*', t).group(0), re.search(r'\s*$', t).group(0)
    return (lead + html.escape(out, quote=False) + tail) if out else ''
ATTR = r'\b(alt|aria-label|placeholder|title|data-w|data-c|data-svc|value)="([^"]*)"'
done = []
def spanish(pg):
    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', pg, flags=re.S)
    for i, p in enumerate(parts):
        if not p or p.startswith('<style'): continue
        if p.startswith('<script'):
            if 'ld+json' in p or len(p) < 200: continue  # skip JSON-LD and the tiny 'js' class script
            done.append(1)
            for en, es in JS:
                assert en in p, f'JS text not found: {en}'
                p = p.replace(en, es)
        elif p.startswith('<'):
            p = re.sub(ATTR, lambda m: f'{m.group(1)}="{html.escape(html.unescape(tr(m.group(2))))}"', p)
            if re.match(r'<meta\b', p) and re.search(r'(name="description"|property="og:(title|description|image:alt)")', p):
                p = re.sub(r'content="([^"]*)"', lambda m: f'content="{html.escape(html.unescape(tr(m.group(1))))}"', p)
        else:
            p = tr(p)
        parts[i] = p
    return ''.join(parts)

EN_SWITCH = '<a class="lang" href="es/" hreflang="es" lang="es" title="Ver en español"><span class="lg-l">Español</span><span class="lg-s">ES</span></a>'
ES_SWITCH = '<a class="lang" href="../" hreflang="en" lang="en" title="View in English"><span class="lg-l">English</span><span class="lg-s">EN</span></a>'
assert EN_SWITCH in h
s = h.replace(EN_SWITCH, ES_SWITCH).replace('<html lang="en">', '<html lang="es">').replace('content="en_US"', 'content="es_US"')
s = s.replace('<link rel="canonical" href="https://kevinbonillapaintingllc.com/">', '<link rel="canonical" href="https://kevinbonillapaintingllc.com/es/">')
for en, es in RAW:
    assert s.count(en) == 1, f'RAW text not found once: {en}'
    s = s.replace(en, es)
s = spanish(s)
for anchor, extra in ADD:
    assert s.count(anchor) == 1, f'ES anchor not found once: {anchor}'
    s = s.replace(anchor, anchor + extra)
assert len(done) == 1, f'page script translated {len(done)} times, expected 1'
css_en = set(re.findall(r'content:"([^"]*[A-Za-z][^"]*)"', h))
left = [c for c in re.findall(r'content:"([^"]*)"', s) if c in css_en]
assert not left, f'CSS text still in English: {left}'
if missing:
    raise SystemExit('Missing Spanish for:\n' + '\n'.join(f'  {k!r}: "",' for k in missing))
check(h, 'en'); check(s, 'es')

# ---- inline images so each page is one file; og:image stays an absolute URL (crawlers need a real file)
MIME = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg'}
def inline(m):
    f = here / 'img' / m.group(2)
    return f'{m.group(1)}="data:{MIME[f.suffix]};base64,{base64.b64encode(f.read_bytes()).decode()}"'
for out, pg in (('index.html', h), ('es/index.html', s)):
    pg = re.sub(r'\b(src|href)="img/([^"]+)"', inline, pg)
    assert '"img/' not in pg, 'image left outside the file'
    (here / out).parent.mkdir(exist_ok=True)
    (here / out).write_text(pg, encoding='utf8')
    print(out, round(len(pg) / 1024), 'KB')
