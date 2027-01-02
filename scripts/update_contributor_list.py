#!/usr/bin/env python3
"""Update the combined public GitHub contributor list for the Starling org."""

import json
import os
import sys
import urllib.error
import urllib.request

ORG = "starling-client"
API = "https://api.github.com"
PER_PAGE = 100
LIMIT = 100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT = os.path.join(ROOT, "_data", "contributor.yml")


def get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "starling-site-contributor-data",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError("GitHub API returned %s for %s: %s" %
                           (error.code, url, detail[:300])) from error


def pages(url):
    page = 1
    while True:
        separator = "&" if "?" in url else "?"
        results = get("%s%sper_page=%d&page=%d" % (url, separator, PER_PAGE, page))
        if not isinstance(results, list):
            raise RuntimeError("Expected a list from GitHub API: " + url)
        yield from results
        if len(results) < PER_PAGE:
            break
        page += 1


def public_repositories():
    url = "%s/orgs/%s/repos?type=public" % (API, ORG)
    return sorted(pages(url), key=lambda repo: repo["full_name"].lower())


def contributor_totals():
    totals = {}
    profiles = {}
    repos = public_repositories()
    for repo in repos:
        for contributor in pages(repo["contributors_url"]):
            # GitHub omits anonymous contributors by default; retain only accounts
            # that have stable profile and avatar URLs for the site.
            login = contributor.get("login")
            if not login:
                continue
            totals[login] = totals.get(login, 0) + int(contributor.get("contributions", 0))
            profiles[login] = {
                "url": contributor["html_url"],
                "avatar": contributor["avatar_url"],
            }
    ranked = sorted(totals, key=lambda login: (-totals[login], login.lower()))[:LIMIT]
    return repos, [
        {"login": login, "contributions": totals[login], **profiles[login]}
        for login in ranked
    ]


def yaml_quote(value):
    return json.dumps(str(value), ensure_ascii=False)


def main():
    if not os.path.isdir(os.path.dirname(OUTPUT)):
        raise SystemExit("no _data directory next to scripts/")
    repos, contributors = contributor_totals()
    lines = ["repo_count: %d" % len(repos), "entry:"]
    for contributor in contributors:
        lines += [
            "  - login: " + yaml_quote(contributor["login"]),
            "    contributions: %d" % contributor["contributions"],
            "    url: " + yaml_quote(contributor["url"]),
            "    avatar: " + yaml_quote(contributor["avatar"]),
        ]
    with open(OUTPUT, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("wrote %s contributors from %s public repositories" %
          (len(contributors), len(repos)))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, KeyError, ValueError) as error:
        raise SystemExit(str(error))
