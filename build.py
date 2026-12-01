#!/usr/bin/env python3
"""src.html + img/ -> index.html (one self-contained file). Fails if a phone, email, anchor or service name is wrong."""
import base64, json, pathlib, re
here = pathlib.Path(__file__).parent
h = (here / 'src.html').read_text(encoding='utf8')
MIME = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg'}
def inline(m):
    f = here / 'img' / m.group(2)
    return f'{m.group(1)}="data:{MIME[f.suffix]};base64,{base64.b64encode(f.read_bytes()).decode()}"'
# og:image stays an absolute URL (crawlers need a real file)
out = re.sub(r'\b(src|href)="img/([^"]+)"', inline, h)
tels = set(re.findall(r'(?:tel|sms):(\+\d+)', h)) | {re.search(r"TEL = '(\+\d+)'", h).group(1)}
assert tels == {'+19087311216'}, tels
mails = set(re.findall(r'mailto:([\w.+-]+@[\w.-]+)', h)) | {re.search(r"MAIL = '([^']+)'", h).group(1)}
assert mails == {'kevinbo1996@gmail.com'}, mails
assert 'wa.me' not in h, 'no WhatsApp number confirmed'
assert h.count('src="img/logo.webp"') == 2 and '#mk' not in h, 'his own logo must be in header and footer'
og = re.search(r'og:image" content="[^"]+/([^"/]+)"', h).group(1)
assert (here / og).exists(), f'share image {og} missing'
assert not re.search(r'href="https?://(www\.)?(kevinbonillapaintingllc\.com|thumbtack)', h.replace('rel="canonical" href="https://kevinbonillapaintingllc.com/"', '')), 'demo must not send visitors to the old site'
ids = set(re.findall(r'\bid="([^"]+)"', h))
missing = [a for a in re.findall(r'href="#([^"]+)"', h) if a not in ids]
assert not missing, missing
svc = set(re.findall(r'name="svc" value="([^"]+)"', h)); cards = set(re.findall(r'data-svc="([^"]+)"', h))
assert cards <= svc, cards - svc
json.loads(re.search(r'ld\+json">(.*?)</script>', h, re.S).group(1))
(here / 'index.html').write_text(out, encoding='utf8')
print('index.html', round(len(out) / 1024), 'KB')
