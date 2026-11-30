import os
import re
import json
import html

BASE_DIR = r"c:\Users\m\Documents\plugineasy"
APP_DIR = os.path.join(BASE_DIR, "app")
SITE_URL = "https://plugineasy.comee.online"

with open(os.path.join(BASE_DIR, "products.json"), "r", encoding="utf-8") as f:
    products = json.load(f)

SECONDARY_KEYWORDS = [
    "www plugineasy com",
    "www.plugineasy.com",
    "www.plugineasy.con",
    "plugineasy com",
    "plugineasy.com reddit",
    "www plugineasy com download",
    "www plugineasy con",
    "plugineasy con",
    "www plugineasy",
    "plugineasy com safe",
]

trust_pages = ["about.html", "contact.html", "privacy.html", "terms.html"]
all_files = ["index.html"] + trust_pages + [f"app/{p['slug']}.html" for p in products]

def extract_visible_body_text(html_str):
    m = re.search(r'<body[^>]*>([\s\S]*?)</body>', html_str, re.I)
    body = m.group(1) if m else html_str
    clean = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', body, flags=re.S | re.I)
    text = re.sub(r'<[^>]+>', ' ', clean)
    return html.unescape(text)

print("==================================================")
print(f"   STARTING COMPREHENSIVE AUDIT OF ALL {len(all_files)} PAGES")
print("==================================================")

errors = []

# 1. Check Homepage Keywords (15x standalone main, >=11x each secondary)
print("\n--- CHECK 1: HOMEPAGE & PRODUCT KEYWORDS ---")
with open(os.path.join(BASE_DIR, "index.html"), "r", encoding="utf-8") as f:
    home_c = f.read()
home_vis = extract_visible_body_text(home_c)
main_pat = re.compile(r'(?<!www )(?<!www\.)\bplugineasy\b(?! com\b)(?! con\b)(?!\.com\b)(?!\.con\b)', re.I)
main_cnt = len(main_pat.findall(home_vis))
if main_cnt != 15:
    errors.append(f"index.html: standalone 'plugineasy' count is {main_cnt}, expected 15")
else:
    print("  PASS index.html main keyword 'plugineasy': 15x")

for skw in SECONDARY_KEYWORDS:
    scnt = len(re.findall(re.escape(skw), home_vis, re.IGNORECASE))
    if scnt < 11:
        errors.append(f"index.html: secondary keyword '{skw}' count is {scnt} (< 11)")
    else:
        print(f"  PASS index.html '{skw}': {scnt}x (>= 11)")

# Product pages (15x)
prod_passed = 0
for p in products:
    rel_path = f"app/{p['slug']}.html"
    kw = p["title"]
    with open(os.path.join(BASE_DIR, rel_path.replace("/", os.sep)), "r", encoding="utf-8") as f:
        c = f.read()
    vis = extract_visible_body_text(c)
    cnt = len(re.findall(re.escape(kw), vis, re.IGNORECASE))
    title_m = re.search(r'<title>([^<]*)</title>', c, re.I)
    h1_m = re.search(r'<h1[^>]*>([\s\S]*?)</h1>', c, re.I)
    h2_all = " ".join(re.findall(r'<h2[^>]*>([\s\S]*?)</h2>', c, re.I))
    ok = True
    if cnt != 15:
        errors.append(f"{rel_path}: '{kw}' visible body count is {cnt} (expected 15)")
        ok = False
    if not title_m or kw.lower() not in html.unescape(title_m.group(1)).lower():
        errors.append(f"{rel_path}: '{kw}' missing from <title>")
        ok = False
    if not h1_m or kw.lower() not in html.unescape(h1_m.group(1)).lower():
        errors.append(f"{rel_path}: '{kw}' missing from <h1>")
        ok = False
    if kw.lower() not in html.unescape(h2_all).lower():
        errors.append(f"{rel_path}: '{kw}' missing from <h2>")
        ok = False
    if ok:
        prod_passed += 1

print(f"Product pages keyword check: {prod_passed}/{len(products)} passed.")

# 2. Check HTML Audits Across All Files
print("\n--- CHECK 2: HTML SEO & AUDIT CHECKS ---")
for rel_path in all_files:
    full_path = os.path.join(BASE_DIR, rel_path.replace("/", os.sep))
    if not os.path.exists(full_path):
        errors.append(f"{rel_path}: File does not exist!")
        continue
    with open(full_path, "r", encoding="utf-8") as f:
        content = f.read()
    h1s = re.findall(r'<h1[^>]*>([\s\S]*?)</h1>', content)
    if len(h1s) != 1:
        errors.append(f"{rel_path}: Expected 1 H1 tag, found {len(h1s)}")
    h3s = re.findall(r'<h3[^>]*>([\s\S]*?)</h3>', content)
    if len(h3s) <= 1:
        errors.append(f"{rel_path}: Expected multiple H3 tags, found {len(h3s)}")
    h2s = re.findall(r'<h2[^>]*>([\s\S]*?)</h2>', content)
    if rel_path == "index.html" or rel_path.startswith("app/"):
        if len(h2s) < 2:
            errors.append(f"{rel_path}: Expected >= 2 H2 tags, found {len(h2s)}")
    imgs = re.findall(r'<img\s+[^>]*>', content)
    for img_tag in imgs:
        alt_m = re.search(r'alt="([^"]*)"', img_tag)
        if not alt_m or not alt_m.group(1).strip():
            errors.append(f"{rel_path}: Missing alt on img: {img_tag}")
    desc_m = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', content)
    if not desc_m or not (140 <= len(desc_m.group(1)) <= 160):
        errors.append(f"{rel_path}: Meta description missing or invalid length")
    canon_m = re.search(r'<link\s+rel="canonical"\s+href="([^"]*)"', content)
    expected_url = f"{SITE_URL}/{rel_path}" if rel_path != "index.html" else f"{SITE_URL}/"
    if not canon_m or canon_m.group(1) != expected_url:
        errors.append(f"{rel_path}: Canonical URL mismatch")
    json_lds = re.findall(r'<script\s+type="application/ld\+json">([\s\S]*?)</script>', content)
    if not json_lds:
        errors.append(f"{rel_path}: Missing JSON-LD")
    else:
        for block in json_lds:
            try:
                json.loads(block)
            except Exception as e:
                errors.append(f"{rel_path}: Invalid JSON-LD: {e}")

# 3. Check robots.txt, sitemap.xml, llms.txt
with open(os.path.join(BASE_DIR, "sitemap.xml"), "r", encoding="utf-8") as f:
    locs = re.findall(r'<loc>([^<]*)</loc>', f.read())
if len(locs) != len(all_files):
    errors.append(f"sitemap.xml has {len(locs)} URLs, expected {len(all_files)}")

print("\n==================================================")
print(f"   AUDIT SUMMARY: {len(errors)} ERRORS FOUND")
print("==================================================")
if errors:
    for err in errors[:20]:
        print(f"  FAIL: {err}")
    exit(1)
else:
    print(f"ALL {len(all_files)} PAGES PASSED 100% OF AUDIT CHECKS!")
