import axios from "axios";

const WIKI_IMG_CACHE: Record<string, string> = {};

// Reliable fallback URLs using ui-avatars.com (no CORS issues, always works)
function fallbackUrl(name: string): string {
  const encoded = encodeURIComponent(name);
  return `https://ui-avatars.com/api/?name=${encoded}&size=256&background=11112b&color=f7c948&bold=true&font-size=0.4`;
}

const NAME_MAPPINGS: Record<string, string> = {
  "Stan Druckenmiller": "Stanley Druckenmiller",
  "Cathie Wood": "Catherine Wood (investor)",
  "Michael Burry": "Michael Burry",
};

export async function getInvestorPhoto(name: string): Promise<string> {
  const searchName = NAME_MAPPINGS[name] || name;
  if (WIKI_IMG_CACHE[searchName]) return WIKI_IMG_CACHE[searchName];

  try {
    const searchUrl = `https://en.wikipedia.org/w/api.php?action=opensearch&search=${encodeURIComponent(searchName)}&limit=1&namespace=0&format=json&origin=*`;
    const searchRes = await axios.get(searchUrl, { timeout: 5000 });

    const canonicalTitle = searchRes.data[1]?.[0] || searchName;

    const imgUrl = `https://en.wikipedia.org/w/api.php?action=query&prop=pageimages&format=json&piprop=original&titles=${encodeURIComponent(canonicalTitle)}&origin=*`;
    const response = await axios.get(imgUrl, { timeout: 5000 });
    const pages = response.data.query.pages;
    const pageId = Object.keys(pages)[0];

    if (pageId && pageId !== "-1" && pages[pageId].original?.source) {
      const rawUrl = pages[pageId].original.source;
      const proxiedUrl = `https://i0.wp.com/${rawUrl.replace(/^https?:\/\//, "")}?w=400&h=400&crop=1`;
      WIKI_IMG_CACHE[searchName] = proxiedUrl;
      return proxiedUrl;
    }
  } catch {
    // Silently fall back
  }

  const fb = fallbackUrl(name);
  WIKI_IMG_CACHE[searchName] = fb;
  return fb;
}
