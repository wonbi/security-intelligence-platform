#!/usr/bin/env python3
"""Send a daily security-news digest to the logged-in Kakao user."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

SEOUL = timezone(timedelta(hours=9))
FEEDS = [
    ("보안뉴스", "https://www.boannews.com/media/news_rss.xml?kind=1"),
    ("CISA", "https://www.cisa.gov/cybersecurity-advisories/all.xml"),
]
MAX_ITEMS = 8
USER_AGENT = "wonbi-security-digest/1.0"


def fetch(url: str, data: bytes | None = None, headers: dict[str, str] | None = None) -> bytes:
    request = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(request, timeout=25) as response:
        return response.read()


def clean(text: str) -> str:
    return re.sub(r"\\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value).astimezone(SEOUL)
    except (TypeError, ValueError, OverflowError):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(SEOUL)
        except ValueError:
            return None


def parse_feed(source: str, url: str) -> list[dict[str, str]]:
    root = ET.fromstring(fetch(url))
    rows = []
    for node in root.findall(".//item") + root.findall(".//{http://www.w3.org/2005/Atom}entry"):
        def value(*names: str) -> str:
            for name in names:
                child = node.find(name)
                if child is not None and child.text:
                    return child.text
            return ""

        link = value("link", "{http://www.w3.org/2005/Atom}link")
        if not link:
            atom_link = node.find("{http://www.w3.org/2005/Atom}link")
            link = atom_link.attrib.get("href", "") if atom_link is not None else ""
        title = clean(value("title", "{http://www.w3.org/2005/Atom}title"))
        summary = clean(value("description", "summary", "{http://www.w3.org/2005/Atom}summary", "{http://www.w3.org/2005/Atom}content"))
        published = parse_date(value("pubDate", "published", "updated", "{http://www.w3.org/2005/Atom}published", "{http://www.w3.org/2005/Atom}updated"))
        if title:
            rows.append({
                "source": source,
                "title": title,
                "summary": summary[:420],
                "link": link,
                "published": published.isoformat() if published else "",
            })
    return rows


def select_items() -> list[dict[str, str]]:
    cutoff = datetime.now(SEOUL) - timedelta(hours=36)
    recent: list[dict[str, str]] = []
    fallback: list[dict[str, str]] = []
    for source, url in FEEDS:
        try:
            items = parse_feed(source, url)
        except Exception as error:
            print(f"[WARN] {source} feed failed: {error}", file=sys.stderr)
            continue
        for item in items:
            fallback.append(item)
            published = parse_date(item["published"])
            if published and published >= cutoff:
                recent.append(item)
    chosen = recent or fallback
    unique: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in sorted(chosen, key=lambda x: x.get("published", ""), reverse=True):
        key = item["link"] or item["title"]
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
        if len(unique) >= MAX_ITEMS:
            break
    if not unique:
        raise RuntimeError("뉴스 피드에서 기사를 가져오지 못했습니다.")
    return unique


def format_digest(items: list[dict[str, str]]) -> str:
    now = datetime.now(SEOUL).strftime("%Y-%m-%d %H:%M")
    lines = [f"[보안뉴스 아침 리포트] {now} KST", "", f"최근 보안 이슈 {len(items)}건", ""]
    for index, item in enumerate(items, 1):
        summary = item["summary"] or "원문에서 세부 내용을 확인하세요."
        lines.extend([
            f"{index}. [{item['source']}] {item['title']}",
            f"   핵심: {summary}",
            f"   원문: {item['link']}" if item["link"] else "   원문 링크 없음",
            "",
        ])
    lines.append("※ RSS 원문을 요약한 참고용 리포트입니다. 실제 대응 전 공식 공지와 원문을 확인하세요.")
    return "\n".join(lines)[:9800]


def refresh_access_token() -> str:
    rest_key = os.environ["KAKAO_REST_API_KEY"]
    refresh_token = os.environ["KAKAO_REFRESH_TOKEN"]
    payload = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "client_id": rest_key,
        "refresh_token": refresh_token,
        **({"client_secret": os.environ["KAKAO_CLIENT_SECRET"]} if os.environ.get("KAKAO_CLIENT_SECRET") else {}),
    }).encode()
    body = json.loads(fetch("https://kauth.kakao.com/oauth/token", payload, {"Content-Type": "application/x-www-form-urlencoded"}))
    if "access_token" not in body:
        raise RuntimeError(f"카카오 액세스 토큰 갱신 실패: {body}")
    return body["access_token"]


def send_to_me(text: str) -> None:
    access_token = refresh_access_token()
    template = {
        "object_type": "text",
        "text": text,
        "link": {
            "web_url": "https://www.boannews.com/",
            "mobile_web_url": "https://www.boannews.com/",
        },
    }
    payload = urllib.parse.urlencode({"template_object": json.dumps(template, ensure_ascii=False)}).encode()
    body = json.loads(fetch(
        "https://kapi.kakao.com/v2/api/talk/memo/default/send",
        payload,
        {"Authorization": f"Bearer {access_token}", "Content-Type": "application/x-www-form-urlencoded"},
    ))
    if body.get("result_code") != 0:
        raise RuntimeError(f"카카오톡 발송 실패: {body}")


if __name__ == "__main__":
    digest = format_digest(select_items())
    print(digest)
    send_to_me(digest)
    print("[OK] Kakao self-message sent.")
