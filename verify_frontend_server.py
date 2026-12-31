import urllib.request

req = urllib.request.Request("http://localhost:5173")
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode("utf-8")
    print("Vite Frontend Server Status:", resp.status)
    print("HTML length:", len(html))
    print("Contains root element:", 'id="root"' in html)
