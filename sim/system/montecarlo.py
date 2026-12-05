"""Random-case sweep: many short runs with random loads, sun, battery level, grid behaviour and part tolerances."""
import random
from multiprocessing import Pool
import numpy as np
from model import *

N_RUNS = 400
T_RUN = 2.6


def build(seed):
    r = random.Random(seed)
    p = Params(C_rail=4.8e-3 * r.uniform(0.75, 1.1), L=0.7e-3 * r.uniform(0.8, 1.2), C_f=10e-6 * r.uniform(0.9, 1.1),
               tau_dab=0.3e-3 * r.uniform(0.7, 2.5), r_bat=0.020 * r.uniform(0.7, 2.0),
               t_open=6e-3 * r.uniform(0.8, 1.5), t_close=12e-3 * r.uniform(0.8, 1.4))
    has_grid = r.random() < 0.6
    g = None
    if has_grid:
        g = Grid(v=r.uniform(185, 255), f=r.uniform(49.0, 51.0), R=r.uniform(0.1, 1.0), L=r.uniform(0.1e-3, 1.5e-3),
                 r_nb=r.choice([1e6, 5.0, 2.0, 1.0]))
    sun = 0.0 if r.random() < 0.5 else r.uniform(0.2, 1.2)
    s = Sim(params=p, ocv_fix=r.uniform(83.0, 114.0), grid=g, want_grid=has_grid, irradiance=sun, t_amb=r.uniform(20, 45), seed=seed)
    desc = dict(seed=seed, grid=has_grid, sun=round(sun, 2), ocv=round(s.ocv, 1))
    ev = []
    s.add(1, LoadR(r.uniform(200, 2300)))
    if r.random() < 0.7: s.add(2, LoadR(r.uniform(200, 2000)))
    if r.random() < 0.5: s.add(2, LoadRect(r.uniform(300, 1300)))
    if r.random() < 0.6: s.add(3, LoadRL(r.uniform(500, 3500), r.uniform(0.75, 0.98)))
    if r.random() < 0.4: ev.append((r.uniform(0.9, 2.2), lambda s: s.add(3, LoadMotor(1200))))
    if r.random() < 0.5:
        ld = LoadR(r.uniform(500, 2400)); ld.on = False; s.add(3, ld); t1 = r.uniform(0.9, 2.0)
        def son(s, ld=ld): ld.on = True
        def soff(s, ld=ld): ld.on = False
        ev.append((t1, son))
        if r.random() < 0.5: ev.append((t1 + r.uniform(0.1, 0.5), soff))
    if sun and r.random() < 0.4:
        g2 = r.uniform(0.1, 1.25); t2 = r.uniform(0.9, 2.0)
        def sunstep(s, g2=g2): s.G = [g2, g2]
        ev.append((t2, sunstep))
    if has_grid and r.random() < 0.85:
        kind = r.choice(['open', 'open', 'short', 'sag']); tc = r.uniform(1.3, 2.0)
        def cut(s, kind=kind, sag=r.uniform(0.3, 0.7)):
            if kind == 'sag': s.grid.sag = sag
            else: s.grid.state = kind
        ev.append((tc, cut)); desc['cut'] = kind
        if r.random() < 0.4:
            def back(s): s.grid.state = 'ok'; s.grid.sag = 1.0
            ev.append((tc + r.uniform(0.05, 0.4), back))
    return s, ev, desc


def one(seed):
    from run_system import sliding_rms, longest
    s, ev, desc = build(seed)
    d = s.run(T_RUN, ev); t = d['t']
    r10 = sliding_rms(d['v_c'], 100); tr = t[50:50 + len(r10)]; ok = tr > 0.15
    av = np.abs(d['v_c'][t > 0.15])
    gap = longest(r10[ok] < 161.0); bad = []
    if s.trip: bad.append('trip: ' + s.trip)
    if s.state == 'stopped': bad.append('stopped')
    if gap > 0.03: bad.append('below 70%% for %.0f ms' % (gap * 1000))
    if d['v_rail'].min() < 350: bad.append('rail %.0f V' % d['v_rail'].min())
    if longest(av > 650) > 0.0002 or longest(av > 455) > 0.001 or longest(av > 390) > 0.003: bad.append('peak %.0f V' % av.max())
    sheds = [e[1] for e in s.events if 'shed' in e[1] or 'short' in e[1]]
    return dict(desc=desc, bad=bad, gap=gap, rail_min=d['v_rail'].min(), rail_max=d['v_rail'].max(), vpk=av.max(),
                il=np.abs(d['i_L']).max(), ib=np.abs(d['i_bat']).max(), sheds=sheds, lost=sum(1 for e in s.events if 'grid lost' in e[1]),
                events=s.events)


def run(n=N_RUNS):
    with Pool(4) as pool: res = pool.map(one, range(1000, 1000 + n))
    fails = [x for x in res if x['bad']]
    gaps = np.array([x['gap'] for x in res]) * 1000
    cuts = [x for x in res if x['lost']]
    out = ["\n## Random-case sweep\n\n",
           f"{n} runs of {T_RUN} s each. Every run draws at random: battery voltage (83 to 114 V at rest), sun (none, or 20% to 120% with a possible jump), "
           "loads on each output (heaters, electronics, motors, an air conditioner start, a load step), and in 60% of runs a grid with random strength "
           "and voltage that is cut, shorted or sagged at a random moment. Part values are spread as well: rail capacitance 75% to 110% (ageing), "
           "filter inductance ±20%, battery resistance 70% to 200%, battery-stage response 0.7 to 2.5 times slower, relay times up to 50% longer.\n\n",
           "| Measure | Value |\n|---|---|\n",
           f"| Runs that met every limit | {n - len(fails)} of {n} |\n",
           f"| Runs with a grid loss | {len(cuts)} |\n",
           f"| Longest time below 70% in any run | {gaps.max():.0f} ms |\n",
           f"| Time below 70%, 95th percentile of runs with a grid loss | {np.percentile([x['gap'] * 1000 for x in cuts], 95) if cuts else 0:.0f} ms |\n",
           f"| Grid losses with more than 20 ms below 70% | {sum(1 for x in cuts if x['gap'] > 0.02)} of {len(cuts)} |\n",
           f"| Lowest rail voltage in any run | {min(x['rail_min'] for x in res):.0f} V |\n",
           f"| Highest rail voltage in any run | {max(x['rail_max'] for x in res):.0f} V |\n",
           f"| Highest output peak in any run | {max(x['vpk'] for x in res):.0f} V |\n",
           f"| Highest bridge current in any run | {max(x['il'] for x in res):.0f} A |\n",
           f"| Highest battery current in any run | {max(x['ib'] for x in res):.0f} A |\n",
           f"| Runs in which an output was shed | {sum(1 for x in res if x['sheds'])} |\n"]
    if fails:
        out.append("\nRuns that missed a limit:\n\n| Seed | Conditions | What went wrong |\n|---|---|---|\n")
        for x in fails[:40]:
            d = x['desc']; cond = f"battery {d['ocv']} V, sun {d['sun']}, " + (f"grid {d.get('cut', 'present')}" if d['grid'] else "no grid")
            out.append(f"| {d['seed']} | {cond} | {'; '.join(x['bad'])} |\n")
    return "".join(out), res


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        x = one(int(sys.argv[1])); print(x['desc'], x['bad']); [print(e) for e in x['events']]
    else:
        txt, res = run(); print(txt)
        from collections import Counter
        print(Counter(s.split(':')[0][9:] for x in res for s in x['sheds']))
