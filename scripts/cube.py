"""A Rubik's Cube that solves itself beside a running timer.

A README cannot run scripts, so every frame is drawn ahead of time onto one long film strip,
and CSS slides the strip past a window.
"""
import math

BEST = "7.59"                                            # my personal best, in seconds
# A full solve in the order speedcubers use. The scramble is this played backward.
SOLVE = {
    "cross": "F' R D L2 B D'",
    "first two layers": "U L U' L' U' R' U R L' U' L U R U' R'",
    "last layer, colors": "R U R' U R U2 R'",
    "last layer, positions": "R U R' F' R U R' U' R' F R2 U' R' U'",
}
MOVES = " ".join(SOLVE.values()).split()
STICKERS = {"U": "#FFD62E", "D": "#F7F7F5", "F": "#19B35A", "B": "#2F6BFF", "R": "#FF8A1F", "L": "#E8283C"}
BODY = "#25212B"

PER_MOVE, SPIN = 4, 30                                   # frames in one turn, and in the victory spin
WAIT, SHOW, RESET = 1, 6, 1.41                           # seconds scrambled, solved, and rewinding
SOLVED = len(MOVES) * PER_MOVE                           # the first frame where the cube is done
LOOP = round(WAIT + float(BEST) + SHOW + RESET)          # a whole number, so the fast digits stay in step
CELL = 480                                               # size of one frame on the strip

FACES = {"R": (0, 1), "L": (0, -1), "U": (1, 1), "D": (1, -1), "F": (2, 1), "B": (2, -1)}
DIGITS = {
    "0": "01110 10001 10001 10001 10001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "10001 10001 10001 11111 00001 00001 00001", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
}


def spin(axis, angle, point):
    """Turn a point around one axis (0 is x, 1 is y, 2 is z)."""
    a, b = (axis + 1) % 3, (axis + 2) % 3
    out = list(point)
    out[a] = point[a] * math.cos(angle) - point[b] * math.sin(angle)
    out[b] = point[a] * math.sin(angle) + point[b] * math.cos(angle)
    return out


def read(move):
    """A move as (axis, side, angle). Clockwise is judged from outside the face."""
    axis, side = FACES[move[0]]
    return axis, side, -side * math.pi / 2 * {"": 1, "'": -1, "2": 2}[move[1:]]


def solved_cube():
    """Every sticker as (the small cube it is on, the way it faces, its color)."""
    out = []
    for face, (axis, side) in FACES.items():
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                cube, way = [0, 0, 0], [0, 0, 0]
                cube[axis], cube[(axis + 1) % 3], cube[(axis + 2) % 3], way[axis] = side, a, b, side
                out.append((tuple(cube), tuple(way), face))
    return out


def turn(cube, move, back=False):
    axis, side, angle = read(move)
    whole = lambda point: tuple(round(v) for v in spin(axis, -angle if back else angle, point))
    return [(whole(at), whole(way), face) if at[axis] == side else (at, way, face) for at, way, face in cube]


def picture(cube, index, yaw, move=None, part=0.0):
    """One frame. A turning cube is two solid slabs, so drawing the far slab first is enough to hide what it should."""
    pitch, eye = .5, 11
    look = lambda p: spin(0, pitch, spin(1, yaw, p))
    lens = spin(1, -yaw, spin(0, -pitch, (0, 0, eye)))                       # where the viewer is, in cube terms
    slabs = [(None, -1.5, 1.5)]
    if move:
        axis, side, angle = read(move)
        moving, still = (True, *sorted((side * .5, side * 1.5))), (False, *sorted((side * .5, side * -1.5)))
        slabs = [still, moving] if (lens[axis] - side * .5) * side > 0 else [moving, still]
    out = []
    for turning, low, high in slabs:
        place = (lambda p: look(spin(axis, angle * part, p))) if turning else look

        def quad(middle, way, halves):
            """The outline of a flat square, or nothing if it faces away."""
            face, normal = place(middle), place(way)
            if sum(n * (e - f) for n, e, f in zip(normal, (0, 0, eye), face)) <= 0:
                return ""
            flat = next(i for i in range(3) if way[i])
            a, b = (flat + 1) % 3, (flat + 2) % 3
            dots = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = list(middle)
                p[a] += i * halves[a]
                p[b] += j * halves[b]
                x, y, z = place(p)
                near = eye / (eye - z) * 84
                dots.append((round(CELL / 2 + x * near) + index * CELL, round(CELL / 2 - y * near)))
            steps = " ".join(f"{q[0]-p[0]} {q[1]-p[1]}" for p, q in zip(dots, dots[1:]))
            return f"M{dots[0][0]} {dots[0][1]}l{steps}z"

        lows, highs = [-1.5] * 3, [1.5] * 3
        if move:
            lows[axis], highs[axis] = low, high
        centre, halves = [(l + h) / 2 for l, h in zip(lows, highs)], [(h - l) / 2 for l, h in zip(lows, highs)]
        body = ""
        for k in range(3):
            for s in (-1, 1):
                middle, way = list(centre), [0, 0, 0]
                middle[k], way[k] = (highs if s > 0 else lows)[k], s
                body += quad(middle, way, halves)
        out.append(f'<path class="qk" d="{body}"/>')
        paint = {}
        for at, way, face in cube:
            if not move or (at[axis] == side) == turning:
                paint[face] = paint.get(face, "") + quad([a + w / 2 for a, w in zip(at, way)], way, (.41, .41, .41))
        out += [f'<path class="q{face}" d="{d}"/>' for face, d in paint.items() if d]
    return "".join(out)


def film():
    cube = solved_cube()
    for move in reversed(MOVES):
        cube = turn(cube, move, back=True)
    home, out, index = -.68, [], 0
    for number, move in enumerate(MOVES):
        for step in range(PER_MOVE):
            sway = .3 * math.sin(math.pi * 2 * index / SOLVED)               # the hands never hold it quite still
            out.append(picture(cube, index, home + sway, move, step / PER_MOVE))
            index += 1
        cube = turn(cube, move)
    for step in range(SPIN + 1):
        ease = 1 - (1 - step / SPIN) ** 3
        out.append(picture(cube, index, home + math.pi * 2 * ease))
        index += 1
    return "".join(out)


FILM = film()


def draw_cube(x, y, size):
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 {CELL} {CELL}">'
            f'<ellipse cx="{CELL/2}" cy="{CELL-34}" rx="128" ry="13" opacity=".22"/><g class="film">{FILM}</g></svg>')


def draw_timer(t, x, y, dot):
    """The time in the same pixels as my name. Three layers take turns: 0.00, the running digits, and the result."""
    wide, tall = 6 * dot, 9 * dot

    def digit(value, left, top):
        return "".join(f"M{left+c*dot:g} {top+r*dot:g}h{dot*.88:g}v{dot*.88:g}h{-dot*.88:g}z"
                       for r, bits in enumerate(DIGITS[value].split()) for c, bit in enumerate(bits) if bit == "1")

    lefts = [0, wide + 2 * dot, 2 * wide + 2 * dot]
    point = f"M{wide:g} {6*dot:g}h{dot*.88:g}v{dot*.88:g}h{-dot*.88:g}z"
    still = lambda time: point + "".join(digit(v, left, 0) for v, left in zip(time.replace(".", ""), lefts))
    reels = "".join(f'<path class="{name}" d="{"".join(digit(str(i), left, i * tall) for i in range(10))}"/>'
                    for name, left in zip(("s1", "s2", "s3"), lefts))
    return (f'<svg x="{x}" y="{y}" width="{3*wide+2*dot:g}" height="{7*dot:g}"><path class="t0" d="{still("0.00")}" fill="{t["soft"]}"/>'
            f'<g class="t1" fill="{t["text"]}"><path d="{point}"/>{reels}</g><path class="t2" d="{still(BEST)}" fill="{t["red"]}"/></svg>')


def style(dot):
    at = lambda seconds: f"{seconds/LOOP*100:.3f}%"
    start, stop, rewind = WAIT, WAIT + float(BEST), LOOP - RESET
    slide = lambda frame: f"transform:translateX({-frame*CELL}px)"
    show = lambda name, first, last: (f"@keyframes {name}{{0%{{opacity:0}}{at(first)}{{opacity:1}}{at(last)}{{opacity:0}}100%{{opacity:0}}}}")
    reel = lambda count: f"translateY({-count*9*dot:g}px)"
    paint = "".join(f".q{face}{{fill:{ink};stroke:{ink}}}" for face, ink in {**STICKERS, "k": BODY}.items())
    return (f"{paint}[class^=q]{{stroke-width:4;stroke-linejoin:round}}"
            f".film{{{slide(SOLVED)};animation:film {LOOP}s infinite}}"
            f"@keyframes film{{0%{{{slide(0)}}}{at(start)}{{{slide(0)};animation-timing-function:steps({SOLVED})}}"
            f"{at(stop)}{{{slide(SOLVED)};animation-timing-function:steps({SPIN})}}"
            f"{at(stop+1.6)}{{{slide(SOLVED+SPIN)};animation-timing-function:step-end}}"
            f"{at(rewind)}{{{slide(SOLVED)};animation-timing-function:steps({SOLVED})}}100%{{{slide(0)}}}}}"
            f".t0,.t1{{opacity:0}}.t0,.t1,.t2{{animation:{LOOP}s step-end infinite}}.t0{{animation-name:t0}}.t1{{animation-name:t1}}.t2{{animation-name:t2}}"
            f"@keyframes t0{{0%{{opacity:1}}{at(start)}{{opacity:0}}{at(rewind)},100%{{opacity:1}}}}"
            + show("t1", start, stop) + show("t2", stop, rewind)
            + f".s1{{animation:s1 {LOOP}s infinite}}.s2{{animation:reel 1s steps(10) infinite}}.s3{{animation:reel .1s steps(10) infinite}}"
              f"@keyframes s1{{0%,{at(start)}{{transform:none;animation-timing-function:steps({int(float(BEST))})}}"
              f"{at(start+int(float(BEST)))},100%{{transform:{reel(int(float(BEST)))}}}}}@keyframes reel{{to{{transform:{reel(10)}}}}}")
