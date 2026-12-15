"""Painterly multi-plane Indian 2D backgrounds in a shared 1920x1080 stage."""
import hashlib
import random


def illustrated_layers(location: dict) -> dict[str, str]:
    kind = location.get('kind', 'village')
    night = location.get('timeOfDay') == 'night'
    dawn = location.get('timeOfDay') in {'dawn', 'evening'}
    rng = random.Random(int(hashlib.sha256(str(location).encode()).hexdigest()[:8], 16))
    ink = '#1a2730' if night else '#58483c'
    sky = ('#0b1628', '#22364d', '#495f72') if night else (
        ('#c98f70', '#ebb98d', '#f6e4bf') if dawn else ('#699eb5', '#9fc4cc', '#e5e3c7')
    )
    wall = ['#5d6b70', '#4f656b', '#6d6560'] if night else ['#cdb592', '#b0bca6', '#c5a088']
    thatch = '#332f2b' if night else '#8b6d46'
    roof = '#353b45' if night else '#725145'
    ground = ('#3d454a', '#232b32') if night else (('#9e8364', '#6d5843') if dawn else ('#8ea270', '#60734a'))
    leaf = ['#13272a', '#213e3d', '#355852', '#4c7066'] if night else ['#334b38', '#4b6844', '#728b59', '#99ab6e']
    glow = '#fbbf65' if night else '#f4d38b'
    water = ('#1e3a4c', '#3c6173') if night else ('#388296', '#74b6bf')

    defs = f'''<defs>
      <linearGradient id="sky" x2="0" y2="1">
        <stop offset="0%" stop-color="{sky[0]}"/><stop offset="58%" stop-color="{sky[1]}"/><stop offset="100%" stop-color="{sky[2]}"/>
      </linearGradient>
      <linearGradient id="floor" x2="0" y2="1">
        <stop offset="0%" stop-color="{ground[0]}"/><stop offset="100%" stop-color="{ground[1]}"/>
      </linearGradient>
      <linearGradient id="pond" x2="0" y2="1">
        <stop offset="0%" stop-color="{water[0]}"/><stop offset="100%" stop-color="{water[1]}"/>
      </linearGradient>
      <radialGradient id="glow"><stop stop-color="{glow}" stop-opacity=".55"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
      <radialGradient id="mist"><stop stop-color="{sky[2]}" stop-opacity=".34"/><stop offset="1" stop-color="{sky[2]}" stop-opacity="0"/></radialGradient>
      <linearGradient id="haze" x2="0" y2="1"><stop offset="0%" stop-color="{sky[2]}" stop-opacity="0"/><stop offset="50%" stop-color="{sky[2]}" stop-opacity=".22"/><stop offset="100%" stop-color="{sky[2]}" stop-opacity="0"/></linearGradient>
      <linearGradient id="shade" x2="0" y2="1"><stop stop-color="#091018" stop-opacity=".28"/><stop offset="50%" stop-color="#091018" stop-opacity="0"/><stop offset="100%" stop-color="#091018" stop-opacity=".35"/></linearGradient>
    </defs>'''

    def tree(x, y, size, back=False, banyan=False):
        bark = '#233033' if night else '#614e3d'
        bark_hi = '#324246' if night else '#7d6752'
        out = [f'<g transform="translate({x} {y}) scale({size})">']
        # Ground contact moss & roots
        out.append(f'<ellipse cx="6" cy="4" rx="95" ry="18" fill="#0d171c" opacity=".32"/>')
        out.append(
            f'<path d="M-76 6 Q-45 -18 -44 -90 Q-22 -165 -36 -275 L-148 -388 L-126 -406 L-18 -314 L0 -492 L24 -492 L26 -324 L156 -432 L172 -412 L42 -276 Q24 -140 82 6 Q24 -12 -76 6Z" fill="{bark}" stroke="{ink}" stroke-width="2.6"/>'
        )
        # Painterly bark highlight strokes & gnarl knot
        out.append(f'<path d="M-24 -12 Q-8 -135 -18 -260 M8 -16 Q16 -140 8 -255" fill="none" stroke="{bark_hi}" stroke-width="6" stroke-linecap="round" opacity=".5"/>')
        out.append(f'<ellipse cx="-4" cy="-145" rx="11" ry="20" fill="{ink}" opacity=".35"/>')
        for i in range(6):
            out.append(f'<path d="M{(-28+i*12)} -14 Q{(-8+i*6)} -130 {(-22+i*8)} -255" fill="none" stroke="{ink}" stroke-width="2" opacity=".3"/>')
        # Layered foliage clusters: dark base canopy -> mid clusters -> sunlit highlight dabs
        count = 40 if back else 105
        for i in range(count):
            lx, ly = rng.uniform(-235, 235), rng.uniform(-570, -295)
            if (lx / 255) ** 2 + ((ly + 430) / 160) ** 2 > 1.12:
                continue
            r = rng.uniform(24, 68)
            if back:
                col = leaf[0]
            elif ly < -470:
                col = leaf[2 if i % 3 else 3]
            elif ly > -365:
                col = leaf[0]
            else:
                col = leaf[rng.randrange(1, 3)]
            out.append(
                f'<path d="M{lx-r:.1f} {ly:.1f} Q{lx-r*.8:.1f} {ly-r:.1f} {lx:.1f} {ly-r*.72:.1f} '
                f'Q{lx+r:.1f} {ly-r:.1f} {lx+r:.1f} {ly:.1f} Q{lx+r*.6:.1f} {ly+r*.6:.1f} {lx:.1f} {ly+r*.48:.1f} '
                f'Q{lx-r:.1f} {ly+r*.65:.1f} {lx-r:.1f} {ly:.1f}Z" fill="{col}" opacity=".94"/>'
            )
        if banyan:
            for dx in [-172, -135, -94, 102, 142, 184]:
                out.append(f'<path d="M{dx} -340 Q{dx-12} -185 {dx+4} -14 M{dx+4} -14 l-15 16 m15 -16 l18 16" fill="none" stroke="{bark}" stroke-width="5.5" stroke-linecap="round"/>')
        out.append('</g>')
        return ''.join(out)

    def shrub(x, y, scale=1.0, blossoms=True):
        out = [f'<g transform="translate({x} {y}) scale({scale})">']
        for dx, dy, rad, c in [(-32, -14, 30, leaf[0]), (28, -12, 28, leaf[0]), (0, -26, 36, leaf[1]), (-18, -32, 22, leaf[2]), (22, -28, 22, leaf[2])]:
            out.append(f'<circle cx="{dx}" cy="{dy}" r="{rad}" fill="{c}"/>')
        if blossoms:
            bcol = '#fda4af' if not night else '#94a3b8'
            for _ in range(7):
                bx, by = rng.uniform(-34, 34), rng.uniform(-44, -10)
                out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="3.8" fill="{bcol}" opacity=".85"/>')
        out.append('</g>')
        return ''.join(out)

    def window(x, y, width=100, height=115, spill=True):
        out = ''
        if spill and night:
            out += f'<ellipse cx="{x+width/2}" cy="{y+height/2}" rx="{width*1.4}" ry="{height*1.15}" fill="url(#glow)" stroke="none" opacity=".55"/>'
        out += f'''<g stroke="{ink}" stroke-width="3"><rect x="{x-8}" y="{y-8}" width="{width+16}" height="{height+16}" fill="{roof}"/>
        <rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{glow if night else '#5c7472'}"/>
        <path d="M{x+width*.33} {y}v{height} M{x+width*.67} {y}v{height} M{x} {y+height*.52}h{width}" stroke-width="2.6"/>
        <path d="M{x-13} {y-10}h-27v{height+20}h27Z M{x+width+13} {y-10}h27v{height+20}h-27Z" fill="{leaf[1]}"/>
        <path d="M{x-15} {y+height+20}h{width+30}" stroke-width="8"/></g>'''
        return out

    def house(x, y, width, height, color, haunted=False, thatched=False):
        top = y - height
        rc = thatch if thatched else roof
        out = [
            f'<g stroke="{ink}" stroke-width="2.8">',
            f'<rect x="{x}" y="{top}" width="{width}" height="{height}" fill="{color}"/>',
            # Subtle mud-plaster damp gradient near bottom
            f'<rect x="{x}" y="{y-70}" width="{width}" height="70" fill="#1e2428" opacity=".16" stroke="none"/>',
            f'<path d="M{x-30} {top+10} L{x+width*.5} {top-130} L{x+width+30} {top+10}Z" fill="{rc}"/>',
        ]
        for j in range(15):
            rx = x - 20 + j * (width + 40) / 14
            out.append(f'<path d="M{x+width*.5} {top-121}L{rx} {top+8}" stroke-width="{1.8 if thatched else 1.1}" opacity=".55"/>')
        out += [
            f'<rect x="{x-22}" y="{top+9}" width="{width+44}" height="15" fill="{roof}"/>',
            f'<path d="M{x+width*.38} {y}V{y-220}Q{x+width*.5} {y-262} {x+width*.62} {y-220}V{y}Z" fill="#243134"/>',
            f'<path d="M{x+width*.405} {y}V{y-212}Q{x+width*.5} {y-240} {x+width*.595} {y-212}V{y}Z" fill="{roof}"/>',
            f'<path d="M{x+width*.5} {y-230}V{y}"/><circle cx="{x+width*.54}" cy="{y-100}" r="5" fill="{glow}"/>',
            f'<rect x="{x+width*.31}" y="{y}" width="{width*.38}" height="13" fill="{wall[0]}"/>',
            f'<rect x="{x+width*.27}" y="{y+13}" width="{width*.46}" height="12" fill="{roof}"/>',
        ]
        out += [window(x + 38, top + 72, width * .19, 104), window(x + width * .73, top + 72, width * .16, 104)]
        # Clay matka water pot beside doorway in village cottages
        if not haunted:
            out.append(f'<ellipse cx="{x+width*.25}" cy="{y+4}" rx="18" ry="15" fill="#9a5b3c"/><ellipse cx="{x+width*.25}" cy="{y-10}" rx="8" ry="3.5" fill="#7c442a"/>')
        for _ in range(38):
            px, py = rng.uniform(x + 8, x + width - 28), rng.uniform(top + 32, y - 12)
            out.append(f'<path d="M{px:.1f} {py:.1f}h{rng.uniform(6, 26):.1f}" opacity=".16" stroke-width="2"/>')
        if haunted:
            out.append(f'<path d="M{x+width*.22} {top+25}l-12 42 16 26 -22 34 10 24 M{x+width*.81} {top+195}l-18 32 14 22 -11 28" fill="none" stroke-width="3.2"/>')
            # Creeping ivy silhouette on haveli wall
            out.append(f'<path d="M{x+width*.15} {y} Q{x+width*.12} {top+160} {x+width*.24} {top+40}" fill="none" stroke="{leaf[0]}" stroke-width="7"/>')
        out.append('</g>')
        return ''.join(out)

    # Plane 1: Far Atmospheric Sky, Clouds, Moon/Sun & Distant Hazy Hills
    far = defs + '<rect width="1920" height="1080" fill="url(#sky)"/>'
    if kind != 'interior':
        far += f'<circle cx="1510" cy="185" r="240" fill="url(#glow)" stroke="none"/><circle cx="1510" cy="185" r="{36 if night else 48}" fill="{("#e5e6d3" if night else "#ffe9b2")}" opacity=".95"/>'
        # Soft multi-puff atmospheric clouds
        for cx, cy, cw in [(290, 175, 160), (880, 140, 200), (1410, 255, 145)]:
            far += (
                f'<path d="M{cx-cw} {cy} Q{cx-cw*.65} {cy-48} {cx-cw*.18} {cy-30} Q{cx+cw*.15} {cy-62} {cx+cw*.5} {cy-26} '
                f'Q{cx+cw*.95} {cy-32} {cx+cw} {cy} Q{cx} {cy+16} {cx-cw} {cy}Z" fill="{sky[2]}" opacity=".16"/>'
            )
        far += f'<path d="M0 595Q290 400 580 575T1160 545T1920 505V1080H0Z" fill="{leaf[0]}" opacity=".34"/>'
        far += f'<path d="M0 645Q360 515 740 620T1450 590T1920 630V1080H0Z" fill="{leaf[0]}" opacity=".46"/>'
        for x in range(-80, 2100, 220):
            far += tree(x, 770, .65, back=True)
        # Seamless vertical haze band softening horizon transition
        far += '<rect y="560" width="1920" height="320" fill="url(#haze)" stroke="none"/>'

    # Plane 2: Detailed Midground Architecture / Trees / Water / Well
    mid = defs + '<path d="M0 808Q960 778 1920 808V1080H0Z" fill="url(#floor)"/>'
    if kind == 'village':
        for i, (x, width, height) in enumerate([(-100, 590, 420), (540, 640, 500), (1250, 730, 455)]):
            mid += house(x, 835, width, height, wall[i], thatched=(i != 1))
        mid += shrub(455, 838, 1.0) + shrub(1220, 845, 0.95)
        mid += f'<path d="M0 885Q700 845 1920 905" stroke="{wall[0]}" stroke-width="5" fill="none" opacity=".48"/>'
        mid += f'<path d="M0 318Q960 438 1920 300" stroke="{ink}" stroke-width="3" fill="none"/>'
    elif kind == 'haunted':
        mid += house(460, 825, 1040, 560, wall[2], haunted=True)
        mid += f'<path d="M400 840h1150M360 862h1230M320 888h1310" stroke="{roof}" stroke-width="18"/>'
        mid += tree(153, 868, 1.42, banyan=True) + tree(1810, 861, 1.12)
        mid += shrub(390, 858, 1.05, blossoms=False) + shrub(1560, 855, 1.0, blossoms=False)
        mid += '<ellipse cx="960" cy="875" rx="760" ry="95" fill="url(#mist)" stroke="none"/>'
    elif kind == 'interior':
        far = defs + f'<rect width="1920" height="1080" fill="{wall[0]}"/><rect y="806" width="1920" height="274" fill="url(#floor)"/>'
        mid = defs + f'<path d="M0 0L220 95V812L0 1080 M1920 0L1710 95V812L1920 1080" fill="{wall[1]}" stroke="{ink}" stroke-width="3"/>'
        mid += window(330, 240, 240, 260)
        mid += f'<path d="M820 807V253Q1040 70 1260 253V807Z" fill="{roof}" stroke="{ink}" stroke-width="8"/><path d="M857 807V270Q1040 120 1223 270V807Z" fill="#23373c"/>'
        mid += f'<path d="M1370 700h340v110h-340Z" fill="#8f5b56" stroke="{ink}" stroke-width="4"/><path d="M1380 800v100m320-100v100" stroke="{roof}" stroke-width="14"/>'
        mid += f'<path d="M1380 380v-90q75-100 150 0v90Z" fill="{roof}"/><circle cx="1455" cy="310" r="53" fill="{glow}" stroke="{ink}" stroke-width="3"/>'
        mid += f'<path d="M220 812h1490" stroke="{roof}" stroke-width="15"/>'
    elif kind == 'temple':
        mid += house(1050, 805, 690, 300, wall[0])
        mid += f'<path d="M1150 500L1250 200L1380 100L1510 200L1610 500Z" fill="{wall[0]}" stroke="{ink}" stroke-width="4"/>'
        for y in range(210, 510, 50):
            mid += f'<path d="M{1160+(500-y)*.3} {y}H{1600-(500-y)*.3}" stroke="{roof}" stroke-width="9"/>'
        mid += tree(220, 860, 1.3, banyan=True) + shrub(520, 842, 0.9)
    else:
        if kind in {'pond', 'waterfall'}:
            mid += '<path d="M1000 790Q1250 720 1920 815V1080H1250Q1390 950 1000 790Z" fill="url(#pond)" opacity=".88"/>'
            for j in range(26):
                wx, wy = rng.uniform(1240, 1900), rng.uniform(825, 1065)
                mid += f'<path d="M{wx:.1f} {wy:.1f}h{rng.uniform(28, 175):.1f}" stroke="#cde4e8" stroke-width="2.4" opacity=".45" stroke-linecap="round"/>'
            for lx, ly in [(1360, 910), (1540, 960), (1710, 880)]:
                mid += f'<ellipse cx="{lx}" cy="{ly}" rx="28" ry="8" fill="{leaf[2]}" stroke="{ink}" stroke-width="1.5"/>'
        else:
            # Stone village/forest well & wooden pulley inspired by Toon Acharya
            mid += (
                f'<g stroke="{ink}" stroke-width="2.5">'
                f'<rect x="860" y="755" width="136" height="68" rx="8" fill="{wall[0]}"/>'
                f'<ellipse cx="928" cy="755" rx="68" ry="15" fill="{roof}"/>'
                f'<path d="M876 755 V 632 M980 755 V 632 M866 640 H 990" stroke="{thatch}" stroke-width="8" stroke-linecap="round"/>'
                f'<circle cx="928" cy="642" r="14" fill="{glow}"/><path d="M928 656 V 738" stroke="#cbd5e1" stroke-width="2.4"/>'
                f'</g>'
            )
            mid += f'<path d="M430 1080Q650 870 1060 796H1190Q920 880 1020 1080Z" fill="{wall[2]}" opacity=".42"/>'
        mid += tree(170, 865, 1.65, banyan=True) + tree(1710, 880, 1.5, banyan=kind == 'forest')
        mid += shrub(430, 862, 1.1) + shrub(1450, 840, 1.05)
        if kind == 'forest':
            mid += tree(1350, 812, .83, back=True)

    # Organic dirt path / grass blade tufts along ground
    for i in range(130):
        gx, gy = rng.uniform(0, 1920), rng.uniform(875, 1080)
        mid += f'<path d="M{gx:.1f} {gy:.1f}l{rng.uniform(4, 30):.1f} -2" stroke="{wall[0]}" opacity=".18" stroke-width="2"/>'
    for _ in range(28):
        tx, ty = rng.uniform(40, 1880), rng.uniform(835, 960)
        mid += f'<path d="M{tx:.1f} {ty:.1f}q-5-14-12-20m12 20q2-18 0-24m0 24q7-13 13-18" fill="none" stroke="{leaf[1]}" stroke-width="2.4" stroke-linecap="round"/>'

    # Plane 3: Foreground Occlusion Silhouette Corners
    near = defs
    if kind == 'interior':
        near += f'<path d="M0 1010H200V1080H0Z" fill="{roof}"/>'
    else:
        for x in [0, 30, 68, 110, 1805, 1845, 1880, 1915]:
            near += f'<path d="M{x} 1080q-32-95-70-150q54 5 66 98q6-122 46-172q-12 102-22 224Z" fill="{leaf[0]}" opacity=".95"/>'

    # Plane 4: Soft Vignette + Atmospheric Sun/Moonlight Tint
    lighting = defs + '<rect width="1920" height="1080" fill="url(#shade)" opacity=".28"/>'
    if night:
        lighting += '<rect width="1920" height="1080" fill="#182b48" opacity=".12"/>'
    elif dawn:
        lighting += '<path d="M1380 0H1920L1160 1080H320Z" fill="#f6d8a4" opacity=".09"/>'
    return dict(far=far, mid=mid, nearForeground=near, lighting=lighting)
