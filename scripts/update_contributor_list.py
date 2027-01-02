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


def add_profile(profiles, account):
    login = account.get("login")
    if not login or login.casefold() == "github-actions[bot]":
        return
    profiles[login.casefold()] = {
        "login": login,
        "url": account["html_url"],
        "avatar": account["avatar_url"],
    }


def contributors():
    profiles = {}
    repos = public_repositories()
    for repo in repos:
        if repo.get("fork"):
            # The contributor endpoint includes inherited history for forks.
            # Merged PR authors are a more useful first-party signal here.
            url = "%s/repos/%s/pulls?state=closed" % (API, repo["full_name"])
            for pull in pages(url):
                if pull.get("merged_at"):
                    add_profile(profiles, pull.get("user") or {})
        else:
            for contributor in pages(repo["contributors_url"]):
                add_profile(profiles, contributor)
    ordered = sorted(profiles.values(), key=lambda person: person["login"].casefold())
    return repos, ordered


def yaml_quote(value):
    return json.dumps(str(value), ensure_ascii=False)


def main():
    if not os.path.isdir(os.path.dirname(OUTPUT)):
        raise SystemExit("no _data directory next to scripts/")
    repos, people = contributors()
    fork_count = sum(1 for repo in repos if repo.get("fork"))
    lines = ["entry:"]
    for person in people:
        lines += [
            "  - login: " + yaml_quote(person["login"]),
            "    url: " + yaml_quote(person["url"]),
            "    avatar: " + yaml_quote(person["avatar"]),
        ]
    with open(OUTPUT, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    print("wrote %s people from %s public repositories (%s forks)" %
          (len(people), len(repos), fork_count))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, KeyError, ValueError) as error:
        raise SystemExit(str(error))
