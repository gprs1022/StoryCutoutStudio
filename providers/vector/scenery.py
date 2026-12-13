"""Original illustrated sets in a shared 1920x1080 stage, with separate depth planes."""
import hashlib
import random


def illustrated_layers(location: dict) -> dict[str, str]:
    kind = location.get('kind', 'village')
    night = location.get('timeOfDay') == 'night'
    dawn = location.get('timeOfDay') in {'dawn', 'evening'}
    rng = random.Random(int(hashlib.sha256(str(location).encode()).hexdigest()[:8], 16))
    ink = '#202e36' if night else '#67564a'
    sky = ('#101e32', '#536373') if night else (('#dfbd98', '#f2dfb9') if dawn else ('#9dbfc0', '#e4ddbf'))
    wall = ['#667276', '#536b70', '#746d69'] if night else ['#c5af8e', '#a8b4a0', '#bf9f89']
    roof = '#3b404a' if night else '#72554b'
    ground = '#4b5154' if night else '#a58c71'
    leaf = ['#182f32', '#294544', '#3b5751'] if night else ['#405744', '#5b7252', '#819068']
    glow = '#f1c779' if night else '#e3c784'
    defs = f'''<defs>
      <linearGradient id="sky" x2="0" y2="1"><stop stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient>
      <linearGradient id="floor" x2="0" y2="1"><stop stop-color="{ground}"/><stop offset="1" stop-color="{ink}"/></linearGradient>
      <radialGradient id="glow"><stop stop-color="{glow}" stop-opacity=".5"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>
      <linearGradient id="shade"><stop stop-color="#101820" stop-opacity=".35"/><stop offset="1" stop-color="#101820" stop-opacity="0"/></linearGradient>
    </defs>'''

    def tree(x, y, size, back=False, banyan=False):
        bark = '#293638' if night else '#6d5a47'
        out = [f'<g transform="translate({x} {y}) scale({size})">']
        out += [f'<path d="M-48 0 Q-14 -120 -33 -265 L-142 -384 L-126 -400 L-15 -310 L2 -486 L23 -486 L24 -322 L151 -427 L165 -409 L41 -278 Q20 -139 65 0 Q13 -14 -48 0Z" fill="{bark}" stroke="{ink}" stroke-width="3"/>']
        for i in range(7):
            out.append(f'<path d="M{(-25+i*11)} -10 Q{(-5+i*5)} -130 {(-20+i*7)} -260" fill="none" stroke="{ink}" stroke-width="2" opacity=".35"/>')
        for i in range(90 if not back else 35):
            lx, ly = rng.uniform(-225, 225), rng.uniform(-560, -300)
            if (lx / 250) ** 2 + ((ly + 425) / 155) ** 2 > 1.1:
                continue
            r = rng.uniform(25, 68)
            col = leaf[0 if back else rng.randrange(3)]
            out.append(f'<path d="M{lx-r} {ly} Q{lx-r*.8} {ly-r} {lx} {ly-r*.7} Q{lx+r} {ly-r} {lx+r} {ly} Q{lx+r*.6} {ly+r*.6} {lx} {ly+r*.45} Q{lx-r} {ly+r*.7} {lx-r} {ly}Z" fill="{col}"/>')
        if banyan:
            for dx in [-169, -134, -96, 104, 140, 181]:
                out.append(f'<path d="M{dx} -340 Q{dx-11} -180 {dx+4} -18 M{dx+4} -18 l-14 18 m14 -18 l17 18" fill="none" stroke="{bark}" stroke-width="5"/>')
        out.append('</g>')
        return ''.join(out)

    def window(x, y, width=100, height=115):
        return f'''<g stroke="{ink}" stroke-width="3"><rect x="{x-8}" y="{y-8}" width="{width+16}" height="{height+16}" fill="{roof}"/>
        <rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{glow if night else '#627a78'}"/>
        <path d="M{x+width/2} {y}v{height} M{x} {y+height*.52}h{width}"/>
        <path d="M{x-13} {y-10}h-27v{height+20}h27Z M{x+width+13} {y-10}h27v{height+20}h-27Z" fill="{leaf[1]}"/>
        <path d="M{x-15} {y+height+20}h{width+30}" stroke-width="8"/></g>'''

    def house(x, y, width, height, color, haunted=False):
        top = y-height
        out = [f'<g stroke="{ink}" stroke-width="3">',
               f'<rect x="{x}" y="{top}" width="{width}" height="{height}" fill="{color}"/>',
               f'<path d="M{x-25} {top+8} L{x+width*.5} {top-125} L{x+width+25} {top+8}Z" fill="{roof}"/>']
        for j in range(13):
            rx = x - 16 + j * (width+32)/12
            out.append(f'<path d="M{x+width*.5} {top-117}L{rx} {top+6}" stroke-width="1" opacity=".55"/>')
        out += [f'<rect x="{x-20}" y="{top+9}" width="{width+40}" height="15" fill="{roof}"/>',
                f'<path d="M{x+width*.38} {y}V{y-220}Q{x+width*.5} {y-260} {x+width*.62} {y-220}V{y}Z" fill="#293739"/>',
                f'<path d="M{x+width*.405} {y}V{y-212}Q{x+width*.5} {y-240} {x+width*.595} {y-212}V{y}Z" fill="{roof}"/>',
                f'<path d="M{x+width*.5} {y-230}V{y}"/><circle cx="{x+width*.54}" cy="{y-100}" r="5" fill="{glow}"/>',
                f'<rect x="{x+width*.31}" y="{y}" width="{width*.38}" height="13" fill="{wall[0]}"/>',
                f'<rect x="{x+width*.27}" y="{y+13}" width="{width*.46}" height="12" fill="{roof}"/>']
        out += [window(x+35, top+70, width*.19, 104), window(x+width*.73, top+70, width*.16, 104)]
        for i in range(32):
            px, py = rng.uniform(x+5, x+width-25), rng.uniform(top+30, y-10)
            out.append(f'<path d="M{px} {py}h{rng.uniform(5,24)}" opacity=".14" stroke-width="2"/>')
        if haunted:
            out.append(f'<path d="M{x+width*.24} {top+25}l-10 38 15 25 -20 30 8 20 M{x+width*.83} {top+200}l-16 30 12 20 -9 25" fill="none" stroke-width="3"/>')
        out.append('</g>')
        return ''.join(out)

    far = defs + '<rect width="1920" height="1080" fill="url(#sky)"/>'
    if kind != 'interior':
        far += f'<circle cx="1510" cy="190" r="190" fill="url(#glow)"/><circle cx="1510" cy="190" r="{34 if night else 46}" fill="{("#dedfc8" if night else "#ffe4aa")}" opacity=".9"/>'
        far += f'<path d="M0 610Q290 410 580 590T1160 560T1920 520V1080H0Z" fill="{leaf[0]}" opacity=".4"/>'
        for x in range(-80,2100,240):
            far += tree(x, 770, .65, back=True)
    mid = defs + '<path d="M0 810Q960 780 1920 810V1080H0Z" fill="url(#floor)"/>'
    if kind == 'village':
        for i, (x, width, height) in enumerate([(-100,590,420),(540,640,500),(1250,730,455)]):
            mid += house(x, 835, width, height, wall[i])
        mid += f'<path d="M0 883Q700 847 1920 900" stroke="{wall[0]}" stroke-width="4" fill="none" opacity=".55"/>'
        mid += f'<path d="M0 318Q960 438 1920 300" stroke="{ink}" stroke-width="3" fill="none"/>'
    elif kind == 'haunted':
        mid += house(460, 825, 1040, 560, wall[2], haunted=True)
        mid += f'<path d="M400 840h1150M360 862h1230M320 888h1310" stroke="{roof}" stroke-width="18"/>'
        mid += tree(153, 868, 1.42, banyan=True) + tree(1810, 861, 1.12)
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
        for y in range(210,510,50):
            mid += f'<path d="M{1160+(500-y)*.3} {y}H{1600-(500-y)*.3}" stroke="{roof}" stroke-width="9"/>'
        mid += tree(220, 860, 1.3)
    else:
        if kind in {'pond', 'waterfall'}:
            mid += '<path d="M1000 790Q1250 720 1920 815V1080H1250Q1390 950 1000 790Z" fill="#698789" opacity=".8"/>'
            for j in range(22):
                x, y = rng.uniform(1250,1900), rng.uniform(830,1060)
                mid += f'<path d="M{x} {y}h{rng.uniform(25,180)}" stroke="#b5c3bc" stroke-width="2" opacity=".4"/>'
        else:
            mid += f'<path d="M450 1080Q650 870 1060 796H1190Q920 880 1020 1080Z" fill="{wall[2]}" opacity=".4"/>'
        mid += tree(170, 865, 1.65, banyan=kind == 'forest') + tree(1710, 880, 1.5, banyan=kind == 'forest')
        if kind == 'forest':
            mid += tree(1350, 812, .83, back=True)
    # Low contrast wall/ground marks give an illustrated surface without heavy image filters.
    for i in range(115):
        x, y = rng.uniform(0,1920), rng.uniform(892,1080)
        mid += f'<path d="M{x} {y}l{rng.uniform(3,30)} -2" stroke="{wall[0]}" opacity=".18" stroke-width="2"/>'
    near = defs
    if kind == 'interior':
        near += f'<path d="M0 1010H200V1080H0Z" fill="{roof}"/>'
    else:
        for x in [0,30,65,105,1810,1850,1880,1910]:
            near += f'<path d="M{x} 1080q-30-80-65-130q50 4 62 87q5-112 42-155q-10 90-21 198Z" fill="{leaf[0]}" opacity=".95"/>'
    lighting = defs + '<rect width="1920" height="1080" fill="url(#shade)" opacity=".18"/>'
    if night:
        lighting += '<rect width="1920" height="1080" fill="#182b48" opacity=".12"/>'
    elif dawn:
        lighting += '<path d="M1400 0H1920L1180 1080H350Z" fill="#f6d8a4" opacity=".06"/>'
    return dict(far=far, mid=mid, nearForeground=near, lighting=lighting)
