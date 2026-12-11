#!/usr/bin/env python3
"""Sync the videos section of index.html from the YouTube channel RSS feed."""
import html
import re
import sys
import urllib.request

CHANNEL_ID = "UCqHg8tsNEU-zk030mXfguYw"
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID
INDEX = "index.html"
MAX_VIDEOS = 12
START = "<!-- VIDEOS:START -->"
END = "<!-- VIDEOS:END -->"
CONTAINER = '<div class="vids" id="vids">'


def fetch_feed():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (video-sync)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse_entries(xml):
    out = []
    for m in re.finditer(r"<entry>(.*?)</entry>", xml, re.S):
        e = m.group(1)
        vid = re.search(r"<yt:videoId>(.*?)</yt:videoId>", e)
        title = re.search(r"<title>(.*?)</title>", e, re.S)
        if vid and title:
            out.append((vid.group(1).strip(), html.unescape(title.group(1).strip())))
    seen = set()
    uniq = []
    for vid_id, title in out:
        key = short_label(title)
        if key in seen:
            continue
        seen.add(key)
        uniq.append((vid_id, title))
    return uniq[:MAX_VIDEOS]


def short_label(title):
    base = title.split("|")[0]
    base = re.sub(r"#\S+", "", base).strip()
    if len(base) > 60:
        base = base[:57].rstrip() + "\u2026"
    return base


def card(vid, title):
    t = html.escape(title, quote=True)
    return (
        '<div class="vv"><iframe src="https://www.youtube.com/embed/%s" title="%s" '
        'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; '
        'picture-in-picture" allowfullscreen loading="lazy"></iframe><span>%s</span></div>'
        % (vid, t, html.escape(short_label(title)))
    )


def build_block(videos):
    return START + "".join(card(v, t) for v, t in videos) + END


def replace_block(doc, block):
    i = doc.find(START)
    j = doc.find(END)
    if i != -1 and j != -1 and j > i:
        return doc[:i] + block + doc[j + len(END):]
    c = doc.find(CONTAINER)
    if c == -1:
        raise SystemExit("videos container not found")
    inner_start = c + len(CONTAINER)
    depth = 1
    k = inner_start
    pat = re.compile(r"<div\b|</div>")
    while depth > 0:
        m = pat.search(doc, k)
        if not m:
            raise SystemExit("container not closed")
        depth += 1 if m.group(0) == "<div" else -1
        k = m.end()
    close_start = k - len("</div>")
    return doc[:inner_start] + block + doc[close_start:]


def main():
    videos = parse_entries(fetch_feed())
    if not videos:
        print("no videos in feed; nothing to do")
        return 0
    with open(INDEX, encoding="utf-8") as f:
        doc = f.read()
    new = replace_block(doc, build_block(videos))
    if new == doc:
        print("videos section already up to date (%d videos)" % len(videos))
        return 0
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(new)
    print("updated videos section with %d videos" % len(videos))
    return 0


if __name__ == "__main__":
    sys.exit(main())
