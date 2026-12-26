"""Draw an arcade snake on a contribution calendar. Uses only the standard library."""

from math import atan2, degrees


def _route(width, counts):
    """Two one-way lanes ensure a continuous loop, even on a sparse calendar.

    Sweep through any column with food outside the current row. Add a few
    turns in long empty stretches so the snake still explores the whole board.
    """
    path = [(-1, 0)]

    def travel(x, y):
        a, b = path[-1]
        dx, dy = (x > a) - (x < a), (y > b) - (y < b)
        while (a, b) != (x, y):
            a, b = a + dx, b + dy
            path.append((a, b))

    def lane(columns, first, last, turns):
        y = first
        for x in columns:
            travel(x, y)
            if x in turns or any((x, r) in counts for r in range(min(first, last), max(first, last) + 1) if r != y):
                y = first + last - y
                travel(x, y)

    lane(range(width), 0, 3, {5, 13, 19, 29, 36, 43, 48})
    travel(width, path[-1][1])
    travel(width, 6)
    lane(reversed(range(width)), 6, 4, {3, 10, 16, 26, 33, 39, 46})
    travel(-1, path[-1][1])
    travel(-1, 0)
    return path[:-1]


def render(weeks):
    """Return a self-contained SVG from GraphQL contributionCalendar.weeks."""
    weeks = list(weeks or [])
    width = max(len(weeks), 53)
    pitch = min(17, 890 / (width - 1))
    left = 480 - (width - 1) * pitch / 2

    def xy(cell):
        x, y = cell
        return left + x * pitch, 105 + (y - 3) * pitch

    # Preserve missing weekdays at both boundaries of the rolling year.
    days = {(i + width - len(weeks), d['weekday']): d['contributionCount']
            for i, w in enumerate(weeks) for d in w['contributionDays']}
    counts = {cell: count for cell, count in days.items() if count > 0}
    peak = max(counts.values(), default=1)
    path = _route(width, counts)
    arrival = {cell: i for i, cell in enumerate(path)}
    n = len(path)
    start = next(i for i, (x, _) in enumerate(path) if x == width // 2)
    speed = max(8, n / 32)
    duration = n / speed
    bite = 0.65 * 100 / n

    # Unwrap angles to avoid spinning on transitions between -180 and +180.
    headings = []
    for i, (x, y) in enumerate(path):
        a, b = path[(i + 1) % n]
        angle = degrees(atan2(b - y, a - x))
        if headings:
            angle = headings[-1] + (angle - headings[-1] + 180) % 360 - 180
        headings.append(angle)

    # CSS transforms work in an external <img>. Give every segment a matching
    # static transform for motion-sensitive viewers and non-animated readers.
    frames = []
    for i in range(n):
        turn = (headings[i] - headings[i - 1] + 180) % 360 - 180
        if turn == 0 and i:
            continue
        x, y = xy(path[i])
        a, b = xy(path[i - 1])
        c, d = xy(path[(i + 1) % n])
        for offset in (-0.4, 0, 0.4):
            if not 0 <= i + offset <= n:
                continue
            if offset < 0:
                px, py, angle = x - offset * (a - x), y - offset * (b - y), headings[i] - turn
            elif offset > 0:
                px, py, angle = x + offset * (c - x), y + offset * (d - y), headings[i]
            else:
                px, py, angle = x + .09 * (a + c - 2*x), y + .09 * (b + d - 2*y), headings[i] - turn / 2
            frames.append(f'{100*(i+offset)/n:.4f}%{{transform:translate({px:.2f}px,{py:.2f}px) rotate({angle:g}deg)}}')
        if not i:
            # The last corner straddles the animation boundary.
            closing = (f'{100*(n-.4)/n:.4f}%{{transform:translate({x:.2f}px,{y+.4*pitch:.2f}px) rotate(270deg)}}'
                       f'100%{{transform:translate({x+.09*pitch:.2f}px,{y+.09*pitch:.2f}px) rotate(315deg)}}')
    frames.append(closing)

    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 960 210" width="960" height="210" role="img" aria-labelledby="title desc">
<title id="title">Contribution snake</title>
<desc id="desc">A neon snake crosses a calendar with {sum(counts.values())} contribution{'s' if sum(counts.values()) != 1 else ''} across {len(counts)} active day{'s' if len(counts) != 1 else ''}. Colored squares refill after each bite.</desc>
<defs>
  <radialGradient id="aura"><stop stop-color="#648fff" stop-opacity=".55"/><stop offset="1" stop-color="#384cfc" stop-opacity="0"/></radialGradient>
  <linearGradient id="rail" gradientUnits="userSpaceOnUse" x1="32" x2="928"><stop stop-color="#70b4ff"/><stop offset=".6" stop-color="#4367ee"/><stop offset="1" stop-color="#aa70ff"/></linearGradient>
  <rect id="tile" x="-6.5" y="-6.5" width="13" height="13" rx="3"/>
  <path id="heart" d="M2 0h4v2h2V0h4v2h2v5h-2v2h-2v2H8v2H6v-2H4V9H2V7H0V2h2Z"/>
  <path id="skull" fill-rule="evenodd" d="M4 0h10v2h2v2h2v8h-3v4h-3v-3h-2v3H8v-3H6v3H3v-4H0V4h2V2h2ZM3 5v4h4V5Zm8 0v4h4V5Z"/>
</defs>
<style>
@keyframes run{{{''.join(frames)}}}
@keyframes bite{{0%,100%{{opacity:1}}{bite:.4f}%,18%{{opacity:0}}22%{{opacity:1}}}}
@keyframes beacon{{0%{{transform:scale(.65);opacity:1}}100%{{transform:scale(1.45);opacity:0}}}}
@media (prefers-reduced-motion:no-preference){{
.runner{{animation:run {duration:.5f}s linear infinite}}
.food{{animation:bite {duration:.5f}s linear infinite}}
.pulse{{animation:beacon 1.65s ease-out infinite}}
}}
</style>
<rect x=".5" y=".5" width="959" height="209" rx="21" fill="#080b17" stroke="#212942"/>
<path d="M64 24h771M32 185h896" stroke="url(#rail)" stroke-opacity=".3"/>
<use xlink:href="#skull" x="32" y="16" fill="#82baff"/>
<g fill="#a484ff"><use xlink:href="#heart" x="865" y="18"/><use xlink:href="#heart" x="889" y="18"/><use xlink:href="#heart" x="913" y="18"/></g>
<path d="M32 185h50m796 0h50" stroke="url(#rail)" stroke-width="3" stroke-linecap="round"/>
<path d="M453 189l5-8m6 8 5-8m6 8 5-8m6 8 5-8m6 8 5-8" stroke="#6476bf" stroke-width="3"/>
<g fill="#19223a">''']

    for x in range(width):
        for y in range(7):
            if days and (x, y) not in days:
                continue
            a, b = xy((x, y))
            out.append(f'<use xlink:href="#tile" x="{a:.2f}" y="{b:.2f}"/>')
    out.append('</g>')

    if len(counts) < 35:
        trail = ' '.join(f'{a:.2f},{b:.2f}' for a, b in map(xy, path))
        out.append(f'<polygon points="{trail}" fill="none" stroke="#3e5076" stroke-width="2.3" stroke-linecap="round" stroke-dasharray=".05 {pitch-.05:.4f}"/>')

    colors = ['#4e76ff', '#7764ff', '#a480ff', '#6adfff']
    for cell, count in sorted(counts.items()):
        a, b = xy(cell)
        color = colors[min(3, int(4 * (count / peak) ** .5))]
        delay = -((start - arrival[cell]) % n) / speed
        out.append(f'<g class="food" transform="translate({a:.2f} {b:.2f})" style="animation-delay:{delay:.5f}s">')
        if len(counts) <= 8:
            out.append('<circle r="30" fill="url(#aura)"/><circle class="pulse" r="12" stroke="#78e9ff" stroke-width="1.4" fill="none"/>')
        out.append(f'<use xlink:href="#tile" fill="{color}"/></g>')

    body = ['#e5ffff', '#92f5ff', '#61dfff', '#4ac8ff', '#43aeff', '#4e95ff', '#517aff',
            '#6067ff', '#6c5bff', '#815aff', '#9861ff', '#a074ff', '#915cea', '#7847cb', '#673db1']
    for i in reversed(range(len(body))):
        a, b = xy(path[start - i])
        angle = headings[start - i]
        radius = 8.7 if i == 0 else min(7.2, 10 - i*.42)
        out.append(f'<g class="runner" transform="translate({a:.2f} {b:.2f}) rotate({angle:g})" style="animation-delay:{(i-start)/speed:.5f}s">'
                   f'<circle r="{radius*3:.2f}" fill="url(#aura)"/>'
                   f'<rect x="{-radius:.2f}" y="{-radius:.2f}" width="{radius*2:.2f}" height="{radius*2:.2f}" rx="{radius*.56:.2f}" fill="{body[i]}"/>')
        if not i:
            out.append('<g fill="#0c1536"><circle cx="3.4" cy="-3.6" r="2.15"/><circle cx="3.4" cy="3.6" r="2.15"/></g>')
        out.append('</g>')
    out.append('</svg>\n')
    return '\n'.join(out)
