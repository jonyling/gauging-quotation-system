import re
import httpx

urls = [
    "https://www.gauging.com.sg/weblinks/",
    "https://www.gauging.com.sg/brand.php",
    "https://www.gauging.com.sg/product.php",
]
for url in urls:
    r = httpx.get(url, timeout=30, follow_redirects=True)
    pdfs = re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', r.text, re.I)
    print(url, "status", r.status_code, "pdfs", len(pdfs))
    for p in pdfs[:5]:
        print(" ", p)
