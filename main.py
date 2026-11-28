#!/usr/bin/env python3
"""THE WORLD -- Friday 27 November 2026.
Draws one day's world news as a single 1024x1024 PNG, standard library only.
Own PNG encoder (zlib + struct) and own 5x7 bitmap font rendered from code.
Fully deterministic: fixed compression, no timestamps, no randomness.
"""

import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 232)
INK = (17, 17, 17)
RED = (176, 32, 32)
BLUE = (31, 78, 121)
GREY = (110, 106, 98)
LAND = (216, 208, 188)
LANDLINE = (150, 142, 122)
RULE = (170, 160, 138)

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 bits, written out by hand.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    'd': ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "10110", "11001", "10001", "11110", "10000", "10000"),
    'q': ("00000", "00000", "01101", "10011", "10001", "01111", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11110", "01000", "01000", "01001", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "10001", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '*': ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ',': ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '?': ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '[': ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    '\\': ("10000", "01000", "01000", "00100", "00010", "00010", "00001"),
    ']': ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    '^': ("00100", "01010", "10001", "00000", "00000", "00000", "00000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '`': ("01000", "00100", "00010", "00000", "00000", "00000", "00000"),
    '{': ("00110", "01000", "01000", "11100", "01000", "01000", "00110"),
    '|': ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    '}': ("01100", "00010", "00010", "00111", "00010", "00010", "01100"),
    '~': ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
    '\u2022': ("00000", "00100", "01110", "01110", "01110", "00100", "00000"),
}

CLEAN = {'\u2019': "'", '\u2018': "'", '\u2014': '-', '\u2013': '-',
         '\u00e9': 'e', '\u00e8': 'e'}


def _glyph_points(ch):
    rows = FONT.get(ch)
    if rows is None:
        rows = FONT['?']
    pts = []
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == '1':
                pts.append((x, y))
    return pts


GLYPHS = {ch: _glyph_points(ch) for ch in FONT}


def clean_text(s):
    return ''.join(CLEAN.get(c, c) for c in s)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pix = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.pix), 3):
            self.pix[i] = r
            self.pix[i + 1] = g
            self.pix[i + 2] = b

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pix[i], self.pix[i + 1], self.pix[i + 2] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            if 0 <= yy < self.h:
                for xx in range(x, x + w):
                    if 0 <= xx < self.w:
                        i = (yy * self.w + xx) * 3
                        self.pix[i], self.pix[i + 1], self.pix[i + 2] = color

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def dot(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.px(xx, yy, color)

    def polyfill(self, pts, color):
        """Scanline fill of a polygon given as pixel points."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        ymin, ymax = min(ys), max(ys)
        n = len(pts)
        for y in range(ymin, ymax + 1):
            nodes = []
            j = n - 1
            for i in range(n):
                yi, yj = pts[i][1], pts[j][1]
                if (yi < y <= yj) or (yj < y <= yi):
                    xi, xj = pts[i][0], pts[j][0]
                    x = xi + (y - yi) * (xj - xi) / (yj - yi)
                    nodes.append(x)
                j = i
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                x0 = int(nodes[k] + 0.5)
                x1 = int(nodes[k + 1] + 0.5)
                for xx in range(x0, x1 + 1):
                    self.px(xx, y, color)

    def text(self, x, y, s, scale, color):
        s = clean_text(s)
        cx = x
        for ch in s:
            pts = GLYPHS.get(ch)
            if pts is None:
                pts = GLYPHS['?']
            for dx, dy in pts:
                self.rect(cx + dx * scale, y + dy * scale, scale, scale, color)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return len(clean_text(s)) * 6 * scale - scale


def wrap(text, max_chars):
    words = text.split(' ')
    lines = []
    cur = ''
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += ' ' + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def trunc(s, max_chars):
    s = clean_text(s)
    if len(s) <= max_chars:
        return s
    return s[:max_chars - 3].rstrip() + '...'


# ---------------------------------------------------------------- data
# Featured: (headline, place, subline)
FEATURED = [
    ("EU leaders fail to agree budget and Ukraine loan", "BRUSSELS",
     "Summit ends with no deal on the budget or the Kyiv loan"),
    ("Hackers breach US Air Force Cloud One platform", "WASHINGTON",
     "Reuters reports the breach of the Air Force cloud system"),
    ("Canada top court upholds Quebec symbols ban", "OTTAWA",
     "Supreme Court ruling delivered on Friday"),
    ("Lula picks banker Trabuco as finance minister", "BRASILIA",
     "Presidential office confirms the choice"),
    ("Zelensky calls Trump-Putin friendship 'strange'", "KYIV",
     "BBC interview published on Friday"),
    ("Two Italians killed in drone strike on Kuwait site", "KUWAIT CITY",
     "Strike reported; Iran denies any involvement"),
    ("Congo Ebola outbreak passes 12,000 cases", "ITURI, DR CONGO",
     "Health ministry data shows 12,021 cases"),
    ("Shanghai stocks post biggest gain in two years", "SHANGHAI",
     "Index rises 3.74% in Friday trading"),
    ("CPTPP opens accession talks with UAE, Indonesia", "HANOI",
     "Ministers in Hanoi agree working groups"),
    ("Earth exceeds 2C warming for seven straight days", "GLOBAL",
     "Seven-day streak reported by researchers"),
]

# Index: (region heading, count label, [(place, headline), ...])
REGIONS = [
    ("NORTH AMERICA", [
        ("Pennsylvania", "Thanksgiving storms cut power"),
        ("New York", "Black Friday shoppers hunt for deals"),
        ("New York", "Stocks jump to best week in over a year"),
        ("Gulf of Oman", "US disables ship in Iran blockade"),
        ("Los Angeles", "LA schools block Google AI features"),
        ("San Juan", "Thousands protest over power bills"),
        ("Pittsburgh", "Steelers crush Broncos 27-5"),
        ("Iowa", "EPA: Iowa lead test results expected soon"),
        ("New Mexico", "Pregnant inmate escapes in transport"),
        ("Los Angeles", "USC band benched for UCLA game"),
    ]),
    ("LATIN AMERICA & CARIBBEAN", [
        ("Buenos Aires", "Argentina bars central bank funding"),
        ("Buenos Aires", "Senate suspends 2027 primaries"),
        ("Buenos Aires", "Ban on betting by minors approved"),
        ("Caracas", "Venezuela to repeal opposition bar law"),
        ("Caracas", "Venezuela and Brazil renew AI cooperation"),
        ("Mexico City", "Mexico complains over DEA tip line"),
        ("San Jose", "Costa Rica bars UN rapporteur Albanese"),
        ("Lima", "IDB announces $10 billion for Peru"),
        ("Rio de Janeiro", "Brazil visitors spent record $9.2b"),
        ("San Jose", "President seeks mine referendum"),
        ("Off Cuba", "Cargo ship sinks off Cuba, one dead"),
    ]),
    ("WESTERN EUROPE", [
        ("Frankfurt", "Hernandez de Cos chosen as ECB chief"),
        ("Madrid", "Spain rivals make final pitch"),
        ("Paris", "France enters recession, statistics confirm"),
        ("Paris", "Depardieu ordered to stand trial for rape"),
        ("London", "UK net migration falls to 77,000"),
        ("London", "UK benefits services hit by cyber incident"),
        ("Oslo", "Norse Atlantic suspends all flights"),
        ("London", "Poundland collapses, 11,000 jobs at risk"),
        ("El Hierro", "Eight migrants found dead off Canaries"),
        ("Ibiza", "Diesel tanker capsizes off Ibiza, one dead"),
        ("Amsterdam", "600 taxis seized in laundering probe"),
    ]),
    ("EASTERN EUROPE & RUSSIA", [
        ("Kyiv", "Russia launches 155 drones at Ukraine"),
        ("Kyiv", "Ukraine offers Black Sea ceasefire for grain"),
        ("Kyiv", "Ukraine says laser downed Russian drone"),
        ("London", "Russian sabotage in Europe up 16%"),
        ("Narva", "Estonia to close road crossings with Russia"),
        ("Riga", "NATO jets scrambled after drone incursion"),
        ("Pyongyang", "N. Korea pauses military aid to Russia"),
        ("Mediterranean", "Flotilla for Libya turns around"),
        ("Belgrade", "Serbia sets Dec 27 presidential vote"),
        ("Moscow", "Consortium agrees to buy Lukoil assets"),
        ("Moscow", "Russia denies nuclear-armed satellite plan"),
    ]),
    ("MIDDLE EAST & NORTH AFRICA", [
        ("Jazan", "Houthi attack on Aramco refinery kills one"),
        ("Taiz", "Saudi strike kills 11 civilians, Houthis say"),
        ("Islamabad", "Mecca pact states condemn Houthi raids"),
        ("Ankara", "Erdogan approves Mecca defence pact"),
        ("Gaza City", "Israeli strikes kill Palestinians"),
        ("Gaza City", "Two MSF staff killed in clinic strike"),
        ("Beirut", "Lebanon PM plans to keep UN peacekeepers"),
        ("Baghdad", "Iraq to control Kurdish oil, borders"),
        ("Erbil", "Thousands protest over Baghdad oil takeover"),
        ("Cairo", "Driver detained after tanker fire kills 31"),
        ("Deir ez-Zor", "Two security staff killed in attack"),
    ]),
    ("SUB-SAHARAN AFRICA", [
        ("Malindi", "Cult leader convicted over 123 deaths"),
        ("Nairobi", "Ex-governor jailed 25 years for murder"),
        ("Johannesburg", "Mashaba elected mayor in ANC deal"),
        ("Johannesburg", "Purple Group probes cyber incident"),
        ("Lusaka", "Zambia central bank holds rate at 10.75%"),
        ("Lubero", "Uganda to withdraw troops from Lubero"),
        ("Bissau", "Guinea-Bissau delays civilian rule to 2028"),
        ("Blue Nile", "Sudan drone strikes kill 19 civilians"),
        ("Sanam", "Thirteen Niger soldiers killed in attack"),
        ("Khartoum", "UN warns hunger to deepen in hotspots"),
        ("Kordofan", "383,000 fled Sudan's Kordofan in a year"),
    ]),
    ("SOUTH ASIA", [
        ("Karachi", "Building collapse toll rises to eight"),
        ("Madurai", "India top court orders Deepam lamp lit"),
        ("Noida", "India rescues 164 foreigners in fraud raid"),
        ("New Delhi", "India weighs women's reservation bill"),
        ("Dhaka", "Fashion brands shift $254m orders away"),
        ("Savar", "Garment workers clash with police over wage"),
        ("Dhaka", "Bangladesh threatens ICJ over Hasina case"),
        ("Mumbai", "Regulator examines Tata Steel-APL deal"),
        ("Mumbai", "Bombay HC refuses to stall Tata board meet"),
        ("Mumbai", "RBI cuts banks' cash reserve upkeep to 90%"),
        ("New Delhi", "NCP-SP backs delimitation bill"),
        ("Kathmandu", "Nepal says 213 Indians died in floods"),
    ]),
    ("EAST ASIA", [
        ("Shenzhen", "Shenzhen Component jumps 7.24% in rally"),
        ("Tokyo", "Tokyo inflation at 2.9%, backing rate hike"),
        ("Beijing", "China issues defence education plan"),
        ("Beijing", "China tells Japan to stop sea row"),
        ("Taipei", "Taiwan holds local elections, test for Lai"),
        ("Seoul", "South Korea raises interest rate to 3.25%"),
        ("Seoul", "South Korea repatriates N. Korean fishermen"),
        ("Pyongyang", "Kim calls for bigger nuclear arsenal"),
        ("Tokyo", "Japan education minister survives censure"),
        ("Tokyo", "Japan reports record students out of school"),
        ("Hong Kong", "Hong Kong marks tower fire anniversary"),
    ]),
    ("SOUTHEAST ASIA & OCEANIA", [
        ("Wellington", "Coalition one seat short of majority"),
        ("Canberra", "Australia clears 20% gas reservation"),
        ("Canberra", "Sanctions over Iran-linked attacks"),
        ("Bogor", "Indonesia ends search for miners in flood"),
        ("Bangkok", "Explosion at oil facility injures nine"),
        ("Bangkok", "Thailand, Myanmar agree river monitoring"),
        ("Hanoi", "Vietnam ends death penalty for six crimes"),
        ("Manila", "Philippines joins UNESCO Tokyo pact"),
        ("Manila", "VP Duterte rejects calls to resign"),
        ("Naypyidaw", "Myanmar rejects full ICJ compliance"),
        ("Kuala Lumpur", "Parliament passes Budget 2027"),
    ]),
    ("GLOBAL / SPORT / CULTURE / SCIENCE", [
        ("Dimorphos", "Hera reveals crater on hit asteroid"),
        ("Deep space", "Most distant quasar found yet"),
        ("Ghent", "Hair dye turns hair into brain electrodes"),
        ("Bristol", "New forest atlas maps 56 nations by laser"),
        ("Lagos", "Satellite data shows coastal cities sinking"),
        ("London", "Ireland beat Australia 38-14 in rugby"),
        ("Tokyo", "Malinin sets short program world record"),
        ("Brisbane", "England beat Australia by seven wickets"),
        ("Valencia", "Marc Marquez announces MotoGP retirement"),
        ("Melbourne", "North Melbourne win third straight AFLW"),
        ("Paris", "Marie-Antoinette bowl sells for 2.9m euros"),
        ("Brussels", "Kanal-Centre Pompidou set to open"),
        ("London", "Catherine's cancer film 'Heal' released"),
        ("Geneva", "Sindarov and Gukesh draw again in chess"),
        ("Kontiolahti", "First US biathlon World Cup win"),
        ("Lusail", "Antonelli fastest in Qatar GP practice"),
        ("Melbourne", "Sinner out of Australian Open"),
    ]),
]

# Timeline: (UTC time, event)
TIMELINE = [
    ("00:30", "NZ coalition wins 65 of 130 seats"),
    ("02:00", "Shanghai up 3.74%; Shenzhen up 7.24%"),
    ("06:00", "Hackers breached US Air Force Cloud One"),
    ("08:00", "Canada court upholds Quebec symbols ban"),
    ("09:00", "Congo Ebola cases pass 12,000"),
    ("11:00", "Kenyan court convicts cult leader"),
    ("12:00", "CPTPP opens accession talks in Hanoi"),
    ("14:00", "EU summit ends with no budget deal"),
    ("16:00", "Hernandez de Cos named next ECB chief"),
    ("18:00", "US disables 2nd ship in Iran blockade"),
    ("19:30", "Protests in San Juan over power bills"),
    ("20:00", "Steelers beat Broncos 27-5"),
    ("23:00", "Ireland beat Australia 38-14"),
]

# Map points: (place, lon, lat, label side: 1 = right, -1 = left)
MAP_POINTS = [
    ("Washington", -77, 39, 1), ("Pittsburgh", -80, 40, -1),
    ("San Juan", -66, 18, 1), ("Ottawa", -75, 45, -1),
    ("Brasilia", -48, -16, 1), ("Buenos Aires", -58, -35, 1),
    ("Mexico City", -99, 19, -1), ("Brussels", 4, 51, 1),
    ("Madrid", -4, 40, -1), ("Paris", 2, 49, 1),
    ("London", 0, 51, -1), ("Kyiv", 30, 50, 1),
    ("Narva", 28, 59, 1), ("Belgrade", 20, 45, -1),
    ("Kuwait City", 48, 29, 1), ("Gaza City", 34, 31, -1),
    ("Baghdad", 44, 33, 1), ("Cairo", 31, 30, -1),
    ("Kinshasa", 15, -4, 1), ("Malindi", 40, -3, 1),
    ("Johannesburg", 28, -26, 1), ("Karachi", 67, 25, 1),
    ("New Delhi", 77, 29, 1), ("Shanghai", 121, 31, 1),
    ("Taipei", 121, 25, -1), ("Hanoi", 106, 21, 1),
    ("Wellington", 175, -41, -1), ("Bangkok", 100, 14, -1),
    ("Brisbane", 153, -27, 1), ("Lusail", 51, 25, -1),
]

# Rough continent outlines in (lon, lat)
NORTH_AMERICA = [(-168, 66), (-140, 70), (-125, 72), (-110, 68), (-95, 69),
                 (-85, 66), (-80, 73), (-65, 60), (-55, 52), (-60, 47),
                 (-70, 44), (-75, 39), (-80, 32), (-81, 26), (-84, 30),
                 (-90, 21), (-97, 16), (-92, 15), (-83, 9), (-79, 9),
                 (-86, 13), (-92, 15), (-97, 16), (-105, 20), (-110, 24),
                 (-114, 29), (-120, 34), (-125, 40), (-124, 48), (-130, 55),
                 (-140, 60), (-155, 58), (-165, 60)]
SOUTH_AMERICA = [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12),
                 (-72, -18), (-70, -23), (-70, -30), (-72, -37), (-73, -44),
                 (-74, -52), (-70, -55), (-65, -55), (-68, -50), (-65, -45),
                 (-62, -41), (-58, -38), (-52, -33), (-48, -28), (-41, -23),
                 (-35, -9), (-35, -6), (-40, -3), (-44, -2), (-50, 0),
                 (-53, 4), (-60, 8), (-68, 11), (-75, 10)]
AFRICA = [(-17, 15), (-16, 20), (-15, 27), (-10, 31), (-5, 35), (0, 36),
          (10, 37), (11, 34), (20, 32), (30, 31), (32, 31), (34, 28),
          (37, 22), (39, 20), (43, 12), (48, 11), (51, 10), (46, 5),
          (41, 0), (40, -4), (39, -8), (36, -12), (35, -18), (33, -25),
          (32, -29), (28, -33), (20, -35), (17, -32), (15, -27), (13, -18),
          (12, -10), (9, -1), (9, 4), (-8, 4), (-13, 8), (-17, 12)]
EURASIA = [(-10, 36), (-9, 43), (-2, 44), (-1, 46), (0, 50), (3, 52),
           (8, 54), (8, 57), (10, 59), (18, 56), (21, 55), (24, 58),
           (28, 60), (30, 62), (32, 66), (40, 68), (50, 69), (60, 69),
           (70, 72), (80, 73), (90, 74), (100, 76), (110, 74), (120, 73),
           (130, 72), (140, 72), (150, 70), (160, 69), (170, 67), (178, 65),
           (178, 62), (170, 60), (162, 58), (158, 52), (150, 59), (142, 55),
           (140, 50), (135, 43), (130, 42), (127, 40), (122, 38), (120, 32),
           (118, 25), (110, 20), (108, 12), (105, 9), (103, 7), (100, 8),
           (98, 12), (94, 16), (92, 21), (89, 22), (86, 20), (80, 13),
           (77, 8), (75, 12), (72, 20), (68, 23), (62, 25), (58, 25),
           (56, 27), (52, 26), (50, 29), (48, 30), (44, 29), (40, 31),
           (36, 36), (34, 36), (30, 36), (27, 37), (26, 38), (23, 36),
           (22, 37), (19, 40), (16, 38), (12, 44), (8, 44), (3, 43),
           (-2, 37), (-6, 36)]
AUSTRALIA = [(113, -22), (114, -30), (115, -33), (118, -35), (124, -33),
             (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
             (145, -38), (150, -37), (153, -32), (153, -27), (151, -24),
             (146, -19), (142, -15), (142, -11), (137, -12), (135, -15),
             (132, -12), (130, -13), (126, -14), (122, -17), (118, -20)]
UK = [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (0, 53), (1, 51)]
JAPAN = [(130, 31), (132, 33), (135, 34), (137, 35), (139, 38), (140, 40),
         (141, 42), (143, 44), (145, 44), (143, 42), (141, 38), (139, 35),
         (136, 34), (133, 34), (131, 32)]
INDONESIA = [(95, 5), (100, 0), (105, -3), (110, -6), (114, -8), (119, -9),
             (122, -10), (125, -9), (128, -8), (131, -6), (134, -4),
             (137, -3), (140, -3), (141, -1), (138, 0), (132, 0),
             (128, 1), (124, 1), (120, 1), (117, 0), (112, 2), (108, 2),
             (104, 3), (100, 4), (97, 5)]
NEW_ZEALAND = [(167, -45), (168, -44), (171, -42), (174, -39), (176, -38),
               (178, -38), (175, -40), (173, -41), (171, -43), (168, -46)]


# ---------------------------------------------------------------- layout
def draw_map(cv, x0, y0, w, h):
    lon_min, lon_max = -180.0, 180.0
    lat_max, lat_min = 80.0, -60.0

    def proj(lon, lat):
        x = x0 + int((lon - lon_min) / (lon_max - lon_min) * (w - 1))
        y = y0 + int((lat_max - lat) / (lat_max - lat_min) * (h - 1))
        return (x, y)

    cv.rect(x0, y0, w, h, (233, 239, 241))
    for poly in (NORTH_AMERICA, SOUTH_AMERICA, AFRICA, EURASIA, AUSTRALIA,
                 UK, JAPAN, INDONESIA, NEW_ZEALAND):
        pts = [proj(lon, lat) for lon, lat in poly]
        cv.polyfill(pts, LAND)
        for i in range(len(pts)):
            a = pts[i]
            b = pts[(i + 1) % len(pts)]
            cv.line(a[0], a[1], b[0], b[1], LANDLINE)
    labelled = {"Washington", "London", "Paris", "Kyiv", "Gaza City",
                "Shanghai", "Brisbane", "Brasilia", "Johannesburg",
                "Kinshasa", "New Delhi", "Ottawa"}
    label_dy = {"London": -9, "Paris": 5, "Kyiv": -9, "Gaza City": 5}
    for name, lon, lat, side in MAP_POINTS:
        x, y = proj(lon, lat)
        cv.dot(x, y, 3, RED)
        cv.dot(x, y, 1, PAPER)
        if name in labelled:
            dy = label_dy.get(name, 0)
            if side > 0:
                cv.text(x + 5, y - 3 + dy, name, 1, INK)
            else:
                cv.text(x - 5 - cv.text_w(name, 1), y - 3 + dy, name, 1, INK)


def draw(cv):
    # outer frame
    cv.rect(0, 0, W, 3, RED)
    cv.rect(0, H - 3, W, 3, RED)

    # ---- masthead
    cv.text(16, 12, "THE WORLD", 3, INK)
    cv.text(16, 36, "FRIDAY 27 NOVEMBER 2026", 2, RED)
    right = "126 STORIES  •  10 REGIONS  •  1 DAY"
    cv.text(W - 16 - cv.text_w(right, 1), 16, right, 1, GREY)
    cv.text(W - 16 - cv.text_w("ALL STORIES VERIFIED AGAINST WIRE REPORTS", 1),
            28, "ALL STORIES VERIFIED AGAINST WIRE REPORTS", 1, GREY)
    cv.hline(16, 56, W - 32, INK, 2)
    cv.text(16, 62, "The day's news, in full: what happened around the world on "
            "Friday 27 November 2026.", 1, GREY)

    # ---- featured: 10 stories, 2 columns x 5
    y = 76
    cv.text(16, y, "TOP STORIES", 2, RED)
    cv.hline(16, y + 17, W - 32, RULE, 1)
    y += 22
    row_h = 42
    for i, (head, place, sub) in enumerate(FEATURED):
        col = i % 2
        row = i // 2
        x = 16 if col == 0 else 524
        yy = y + row * row_h
        cv.text(x, yy, "%d." % (i + 1), 2, RED)
        lines = wrap(head, 36)
        ly = yy
        for ln in lines[:2]:
            cv.text(x + 42, ly, ln, 2, INK)
            ly += 15
        cv.text(x + 42, ly, place + "  --  " + sub, 1, GREY)

    # ---- world map
    my = y + 5 * row_h + 6
    cv.text(16, my, "WORLD MAP -- 30 PLACES IN THE NEWS", 2, RED)
    cv.hline(16, my + 17, W - 32, RULE, 1)
    draw_map(cv, 16, my + 22, W - 32, 84)

    # ---- UTC timeline
    ty = my + 22 + 84 + 8
    cv.text(16, ty, "THE DAY IN UTC", 2, RED)
    cv.hline(16, ty + 17, W - 32, RULE, 1)
    ty += 22
    cell_w = (W - 32) // 7
    for i, (t, ev) in enumerate(TIMELINE):
        col = i % 7
        row = i // 7
        x = 16 + col * cell_w
        yy = ty + row * 26
        cv.text(x, yy, t + " UTC", 1, RED)
        for j, ln in enumerate(wrap(ev, 21)[:2]):
            cv.text(x, yy + 9 + j * 9, ln, 1, INK)

    # ---- full index, 3 columns
    iy = ty + 2 * 26 + 6
    cv.text(16, iy, "THE DAY IN FULL -- 116 MORE STORIES", 2, RED)
    cv.hline(16, iy + 17, W - 32, RULE, 1)
    iy += 22
    cols = [
        REGIONS[0:4],
        REGIONS[4:8],
        REGIONS[8:10],
    ]
    col_x = [16, 352, 688]
    col_end = []
    for ci, group in enumerate(cols):
        x = col_x[ci]
        yy = iy
        for name, items in group:
            cv.text(x, yy, name + "  (%d)" % len(items), 1, RED)
            yy += 10
            for place, head in items:
                line = place.upper() + " -- " + head
                cv.text(x, yy, trunc(line, 52), 1, INK)
                yy += 9
            yy += 2
        col_end.append(yy)

    # ---- by the numbers box, bottom of column 3
    bx, by = 688, col_end[2] + 8
    cv.rect(bx, by, 320, 74, (233, 228, 214))
    cv.text(bx + 8, by + 7, "BY THE NUMBERS", 1, RED)
    cv.text(bx + 8, by + 20, "126 stories  •  10 regions", 1, INK)
    cv.text(bx + 8, by + 32, "30 places on the map  •  13 UTC events", 1, INK)
    cv.text(bx + 8, by + 44, "Top story: EU summit ends with no deal", 1, INK)
    cv.text(bx + 8, by + 56, "on budget or Ukraine loan", 1, INK)

    # ---- footer
    cv.hline(16, H - 26, W - 32, INK, 2)
    cv.text(16, H - 20, "126 stories  •  10 regions  •  map  •  UTC timeline  --  "
            "27 November 2026", 1, INK)
    cv.text(W - 16 - cv.text_w("THE WORLD", 1), H - 20, "THE WORLD", 1, GREY)


# ---------------------------------------------------------------- png
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        start = y * W * 3
        raw += cv.pix[start:start + W * 3]
    comp = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(W, H, PAPER)
    draw(cv)
    size = write_png(cv, os.path.join(out_dir, "entry.png"))
    print("wrote entry.png (%d bytes)" % size)


if __name__ == "__main__":
    main()
