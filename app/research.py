import httpx, xml.etree.ElementTree as ET
ARXIV = "http://export.arxiv.org/api/query"
async def search_arxiv(query, limit=8):
    params = {"search_query": f'all:{query}', "start": 0, "max_results": min(max(int(limit), 1), 20), "sortBy": "relevance"}
    async with httpx.AsyncClient(timeout=25, follow_redirects=True) as c:
        r = await c.get(ARXIV, params=params); r.raise_for_status()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try: root = ET.fromstring(r.text)
    except ET.ParseError: return []
    out = []
    for e in root.findall("a:entry", ns):
        link=e.find("a:id",ns); title=e.find("a:title",ns); summary=e.find("a:summary",ns)
        authors=[x.text for x in e.findall("a:author/a:name",ns)]
        out.append({"title":" ".join((title.text or "").split()) if title is not None else "",
                    "url":link.text if link is not None else "",
                    "summary":" ".join((summary.text or "").split()) if summary is not None else "",
                    "authors":authors})
    return out
