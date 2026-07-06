"""Fetch public GitHub profile and repositories."""

from __future__ import annotations

import re
from typing import Any

import httpx


def parse_github_username(url: str) -> str:
    url = url.strip().rstrip("/")
    match = re.search(r"github\.com/([A-Za-z0-9_-]+)", url)
    if not match:
        raise ValueError("URL de GitHub inválida.")
    username = match.group(1)
    if username in {"settings", "login", "signup", "features"}:
        raise ValueError("URL de GitHub inválida.")
    return username


async def fetch_github_context(github_url: str | None) -> dict[str, Any]:
    if not (github_url or "").strip():
        return {"available": False, "message": "No proporcionado"}

    username = parse_github_username(github_url)
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "MiCV-Desktop/1.0",
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        user_resp = await client.get(f"https://api.github.com/users/{username}", headers=headers)
        if user_resp.status_code == 404:
            raise ValueError(f"Usuario de GitHub no encontrado: {username}")
        user_resp.raise_for_status()
        user = user_resp.json()

        repos_resp = await client.get(
            f"https://api.github.com/users/{username}/repos",
            params={"sort": "updated", "per_page": 10},
            headers=headers,
        )
        repos_resp.raise_for_status()
        repos = repos_resp.json()

    top_repos = []
    for repo in repos[:10]:
        top_repos.append(
            {
                "name": repo.get("name"),
                "description": repo.get("description") or "",
                "language": repo.get("language") or "",
                "stars": repo.get("stargazers_count", 0),
                "url": repo.get("html_url"),
                "topics": repo.get("topics", []),
            }
        )

    languages: set[str] = set()
    for repo in top_repos:
        if repo["language"]:
            languages.add(repo["language"])

    return {
        "available": True,
        "username": username,
        "name": user.get("name") or username,
        "bio": user.get("bio") or "",
        "location": user.get("location") or "",
        "public_repos": user.get("public_repos", 0),
        "profile_url": user.get("html_url"),
        "top_repos": top_repos,
        "languages": sorted(languages),
    }
