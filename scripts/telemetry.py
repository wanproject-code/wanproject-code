"""Public repository telemetry; no external Python packages required."""
import json
import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

TZ = ZoneInfo('Asia/Kuala_Lumpur')
PERIODS = ('Morning', 'Daytime', 'Evening', 'Night')
DAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')


def period(hour):
    if 6 <= hour < 12:
        return 'Morning'
    if 12 <= hour < 18:
        return 'Daytime'
    if 18 <= hour < 24:
        return 'Evening'
    return 'Night'


def api_pages(path, params, token, empty_ok=False):
    url = 'https://api.github.com' + path + '?' + urlencode({**params, 'per_page': 100})
    while url:
        req = Request(url, headers={'Authorization': 'Bearer ' + token,
                                   'Accept': 'application/vnd.github+json',
                                   'X-GitHub-Api-Version': '2022-11-28',
                                   'User-Agent': 'WanProject-Profile-Telemetry'})
        try:
            with urlopen(req, timeout=45) as response:
                data = json.load(response)
                links = response.headers.get('Link', '')
        except HTTPError as exc:
            if empty_ok and exc.code == 409:
                return  # Empty Git repository.
            raise RuntimeError(f'GitHub API HTTP {exc.code} for {path}; previous profile preserved') from exc
        if not isinstance(data, list):
            raise RuntimeError(f'Unexpected API payload for {path}')
        yield from data
        url = None
        for link in links.split(','):
            if 'rel="next"' in link:
                url = link.split(';', 1)[0].strip().strip('<>')
                if not url.startswith('https://api.github.com/'):
                    raise RuntimeError('Unexpected pagination host')
                break


def collect(user, token, now):
    since = now - timedelta(days=365)
    time_counts = Counter({p: 0 for p in PERIODS})
    days = Counter({d: 0 for d in DAYS})
    languages = Counter()
    seen = set()
    repos = [r for r in api_pages('/users/' + quote(user, safe='') + '/repos', {'type': 'owner'}, token)
             if not r.get('private') and not r.get('fork') and r['owner']['login'].lower() == user.lower()]
    for repo in repos:
        if repo.get('language'):
            languages[repo['language']] += 1
        if not repo.get('default_branch'):
            continue
        path = '/repos/' + '/'.join(quote(p, safe='') for p in repo['full_name'].split('/')) + '/commits'
        params = {'sha': repo['default_branch'], 'author': user,
                  'since': since.isoformat(), 'until': now.isoformat()}
        for item in api_pages(path, params, token, empty_ok=True):
            author = item.get('author') or {}
            if author.get('login', '').lower() != user.lower():
                continue
            sha = item['sha']
            if sha in seen:
                continue
            dt = datetime.fromisoformat(item['commit']['author']['date'].replace('Z', '+00:00'))
            if not since <= dt <= now:
                continue
            seen.add(sha)
            local = dt.astimezone(TZ)
            time_counts[period(local.hour)] += 1
            days[DAYS[local.weekday()]] += 1
    return time_counts, days, languages, len(repos)


def render(time_counts, days, languages, repos, now):
    commit_total = sum(time_counts.values())
    lang_total = sum(languages.values())
    if sum(days.values()) != commit_total:
        raise ValueError('Commit totals do not match')
    ranked = sorted(languages.items(), key=lambda p: (-p[1], p[0].lower()))
    lang_rows = ranked[:7]
    if len(ranked) > 7:
        lang_rows.append(('Other languages', sum(n for _, n in ranked[7:])))
    if not lang_rows:
        lang_rows = [('No detected language', 0)]
    groups = [('01 / Commit Time Distribution', list(time_counts.items()), commit_total, 'commits'),
              ('02 / Productivity by Day', list(days.items()), commit_total, 'commits'),
              ('03 / Language Distribution', lang_rows, lang_total, 'repos')]
    height = 172 + sum(59 + len(rows)*30 for _, rows, _, _ in groups)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}" role="img" aria-label="Activity and Language Telemetry">',
             '<defs><linearGradient id="bar"><stop stop-color="#8655cd"/><stop offset="1" stop-color="#e3be76"/></linearGradient></defs>',
             f'<rect x="1" y="1" width="998" height="{height-2}" rx="15" fill="#100c16" stroke="#56376d"/>']
    def text(x, y, value, size=17, color='#e8ddf7', weight='normal', anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="monospace" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')
    text(26, 36, 'ACTIVITY & LANGUAGE TELEMETRY', 24, '#e3be76', 'bold')
    text(26, 62, f'{commit_total:,} authored commits  /  {repos:,} public repositories  /  {lang_total:,} language-classified', 15, '#c1abd9')
    text(26, 85, 'Rolling 365 days • MYT (UTC+8) • public owned non-fork repositories', 14, '#ac94ca')
    y = 104
    for title, rows, total, unit in groups:
        boxh = 44 + len(rows)*30
        parts.append(f'<rect x="20" y="{y}" width="960" height="{boxh}" rx="9" fill="#1a1225" stroke="#38274c"/>')
        text(38, y+26, title, 18, '#e3be76', 'bold')
        for i, (label, count) in enumerate(rows):
            yy = y+52+i*30
            percentage = count / total * 100 if total else 0
            label = label if len(label) <= 24 else label[:21]+'…'
            text(38, yy, label, 16)
            text(410, yy, f'{count:,} {unit}', 16, '#d7c5f1', anchor='end')
            parts.append(f'<rect x="435" y="{yy-13}" width="405" height="15" rx="4" fill="#30233e"/>')
            if count:
                parts.append(f'<rect x="435" y="{yy-13}" width="{405*percentage/100:.2f}" height="15" rx="4" fill="url(#bar)"/>')
            text(955, yy, f'{percentage:6.2f}%', 16, '#f0cf87', anchor='end')
        y += boxh + 15
    text(26, y+8, 'Morning 06–11  /  Daytime 12–17  /  Evening 18–23  /  Night 00–05', 13, '#ac94ca')
    text(26, y+30, f'Updated {now.astimezone(TZ):%Y-%m-%d %H:%M} MYT • Language shares use classified repositories only.', 13, '#ac94ca')
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


if __name__ == '__main__':
    now = datetime.now(timezone.utc)
    stats = collect(os.environ['PROFILE_USER'], os.environ['GH_TOKEN'], now)
    Path('assets/telemetry.svg').write_text(render(*stats, now), encoding='utf-8')
    print(f'Generated telemetry from {stats[3]} repositories and {sum(stats[0].values())} distinct commits')
