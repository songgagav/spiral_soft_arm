import io

p = 'v30_authorarm.py'
s = io.open(p, encoding='utf-8', newline='').read()

old = '''def build_barrel_drum(station, r_core_j, r_core_j1, secn):
    """THE AUTHOR's DRUM, IN THE GLOBAL FRAME.'''

new = '''#: THE LOFT's STATION COUNT. *** IT MUST BE **ENOUGH** TO RESOLVE THE
#: BARREL's **TIP's** TAPER (*** 0.09 OF THE LENGTH ***), *** OR THE SHARP
#: *** TIP IS CHORDED AND THE DRUM IS TOO SMALL. *** *** (WITH **13**
#: *** STATIONS THE TIP's TAPER HAD **ONE** STATION IN IT *** AND THE DRUM
#: *** WAS **13 %** SHORT AT THE TIP.)
N_STATIONS = 25


def build_barrel_drum(station, r_core_j, r_core_j1, secn):
    """THE AUTHOR's DRUM, IN THE GLOBAL FRAME.'''

assert old in s
s = s.replace(old, new)

old = '''    n_st = 13
    wires = []
    length = station["the_len"]
    for k in range(n_st):
        xl = length * k / (n_st - 1)
        x = station["the_x"] - 0.5 * length + xl
        r_core = (r_core_j + (r_core_j1 - r_core_j)
                  * (xl / max(1e-9, length)))
        prof_max = station["the_r_out"]
        r_out = the_barrel_radius(prof_max, r_core, xl, length)
        wires.append(cad._wire(the_scaled_section(prof, r_out, r_core), x))
    return cad.cq.Solid.makeLoft(wires, ruled=True)'''

new = '''    n_st = N_STATIONS
    wires = []
    length = station["the_len"]
    for k in range(n_st):
        xl = length * k / (n_st - 1)
        x = station["the_x"] - 0.5 * length + xl
        r_core = (r_core_j + (r_core_j1 - r_core_j)
                  * (xl / max(1e-9, length)))
        prof_max = station["the_r_out"]
        r_out = the_barrel_radius(prof_max, r_core, xl, length)
        outer, _bore, _cables = the_scaled_boundary(secn, r_out, r_core)
        wires.append(cad._wire(outer, x))
    return cad.cq.Solid.makeLoft(wires, ruled=True)


def build_barrel_drum_cut(station, r_core_j, r_core_j1, secn):
    """THE AUTHOR's DRUM, WITH THE **BORE** AND THE **CABLE HOLES** CUT.

    *** THE OUTER IS THE **TRUE BOUNDARY** (*** LOFTED AS A BARREL ***), AND
    *** THE **THREE CABLE HOLES** ARE CUT **THROUGH** ALONG THE DRUM, *** SO
    *** THE CABLE RUNS **ON THE CORE** AND ITS MOMENT ARM IS
    *** `r_core + 0.875 mm`.

    *** AND THE HOLES ARE **SCALED WITH THE DRUM** (*** THE SAME AFFINE MAP
    *** *** AS THE OUTER ***), *** WHICH IS **MEASURED**: *** THE CABLE
    *** *** HOLE's RADIUS RUNS **0.537 mm** AT THE TIP TO **0.874 mm** AT THE
    *** *** ROOT (*** AND THE FILAMENT IS **1.75 mm** IN DIAMETER, *** SO
    *** *** THE HOLE IS **TOO SMALL FOR THE CABLE** *** -- *** A REAL FINDING,
    *** *** AND THE AUTHOR's OWN HOLE IS FOR A **THINNER** LINE ***).
    """
    solid = build_barrel_drum(station, r_core_j, r_core_j1, secn)
    length = station["the_len"]
    x0 = station["the_x"] - 0.5 * length
    # *** THE CUTTERS: *** ONE **PRISM** PER HOLE, *** SWEPT THE WHOLE
    # *** DRUM. *** *** THE PRISM IS THE HOLE's **SCALED** POLYGON, *** AND
    # *** THE SCALE VARIES ALONG THE DRUM, *** SO THE PRISM IS A **LOFT**
    # *** OF THE HOLE AT EVERY STATION (*** AND THE HOLE IS **CUT** WITH THE
    # *** **LOFT's** SOLID, *** NOT WITH A CONE ***).
    cutters = []
    n_st = N_STATIONS
    for ci, hole in enumerate(secn["the_cables"]):
        wires = []
        for k in range(n_st):
            xl = length * k / (n_st - 1)
            x = x0 + xl
            r_core = (r_core_j + (r_core_j1 - r_core_j)
                      * (xl / max(1e-9, length)))
            r_out = the_barrel_radius(station["the_r_out"], r_core, xl, length)
            _o, _b, cabs = the_scaled_boundary(secn, r_out, r_core)
            wires.append(cad._wire(cabs[ci], x))
        cutters.append(cad.cq.Solid.makeLoft(wires, ruled=True))
    for c in cutters:
        solid = solid.cut(cad.cq.Workplane(obj=c))
    return solid'''

assert old in s, 'the drum body not found'
s = s.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched')
