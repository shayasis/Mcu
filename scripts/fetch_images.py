"""Download a thumbnail for every data-wiki title in index.html into images/."""
import json, re, hashlib, os, time, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "mcu-study-site/1.0 (GitHub Actions image fetch)"}
html = open("index.html", encoding="utf-8").read()
titles = sorted(set(re.findall(r'data-wiki="([^"]+)"', html)))
os.makedirs("images", exist_ok=True)

def get(url):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 5:
                raise
            wait = int(e.headers.get("Retry-After") or 0) or 5 * (attempt + 1)
            print("retry in", wait, "s:", e.code, url)
            time.sleep(wait)

manifest = {}
for i in range(0, len(titles), 40):
    chunk = titles[i:i + 40]
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "redirects": 1, "prop": "pageimages",
        "piprop": "thumbnail", "pithumbsize": 400, "pilicense": "any", "pilimit": 50,
        "titles": "|".join(chunk)})
    data = json.loads(get("https://en.wikipedia.org/w/api.php?" + q))["query"]
    alias = {t: t for t in chunk}
    for key in ("normalized", "redirects"):
        for n in data.get(key, []):
            for k, v in alias.items():
                if v == n["from"]:
                    alias[k] = n["to"]
    by_title = {p["title"]: p["thumbnail"]["source"]
                for p in data.get("pages", {}).values() if "thumbnail" in p}
    for t in chunk:
        src = by_title.get(alias[t])
        if not src:
            print("no image:", t)
            continue
        ext = os.path.splitext(urllib.parse.urlparse(src).path)[1].lower() or ".jpg"
        name = hashlib.md5(t.encode()).hexdigest()[:12] + ext
        try:
            body = get(src)
        except Exception as e:
            print("failed:", t, e)
            continue
        with open(os.path.join("images", name), "wb") as f:
            f.write(body)
        manifest[t] = "images/" + name
        print("ok:", t, "->", name)
        time.sleep(1.5)

with open("images/manifest.json", "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=1, sort_keys=True)
print(len(manifest), "of", len(titles), "images saved")
