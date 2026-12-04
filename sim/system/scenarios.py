"""Test scenarios for the whole-inverter model. Each returns (sim, duration, events, options)."""
import random
from model import *


def base(soc=0.6, **kw):
    return Sim(soc=soc, **kw)


def on(out, load):
    return lambda s: s.add(out, load)


def off(load):
    def f(s): load.on = False
    return f


def setattr_(obj_name, attr, val):
    def f(s): setattr(getattr(s, obj_name) if obj_name else s, attr, val)
    return f


def gridstate(state, sag=1.0):
    def f(s): s.grid.state = state; s.grid.sag = sag
    return f


SC = {}


def scenario(name, title, group):
    def deco(fn):
        SC[name] = (title, group, fn); return fn
    return deco


# ------------------------------------------------------------------ loads, running from the battery
def _steps(ocv_fix, soc=0.6):
    s = base(soc=soc, ocv_fix=ocv_fix)
    a, b, c = LoadR(2500), LoadR(3500), LoadR(6000)
    ev = [(0.3, on(1, a)), (0.3, on(2, b)), (0.3, on(3, c)), (0.9, off(a)), (0.9, off(b)), (0.9, off(c))]
    return s, 1.3, ev, dict(thd=(0.6, 0.9), ripple=(0.6, 0.9))


@scenario('L1', 'Load step 0 to 12 kW and back, battery at 104 V', 'Loads on battery')
def L1(): return _steps(None)


@scenario('L2', 'Load step 0 to 12 kW and back, battery nearly empty (84 V at rest)', 'Loads on battery')
def L2(): return _steps(84.0)


@scenario('L3', 'Load step 0 to 12 kW and back, battery full (113.5 V at rest)', 'Loads on battery')
def L3(): return _steps(113.5)


@scenario('L4', '12 kVA at power factor 0.8 switched on at once', 'Loads on battery')
def L4():
    s = base()
    ev = [(0.3, on(1, LoadRL(2500, 0.8))), (0.3, on(2, LoadRL(3500, 0.8))), (0.3, on(3, LoadRL(6000, 0.8)))]
    return s, 1.0, ev, dict(thd=(0.7, 1.0), ripple=(0.7, 1.0))


@scenario('L5', 'One air conditioner (1.2 kW, starting current 5.5 times) starts on a 6 kW base load', 'Loads on battery')
def L5():
    s = base(); s.add(1, LoadR(2500)); s.add(2, LoadR(3500))
    return s, 1.6, [(0.3, on(3, LoadMotor(1200)))], {}


@scenario('L6', 'Two air conditioners start together on a 6 kW base load', 'Loads on battery')
def L6():
    s = base(); s.add(1, LoadR(2500)); s.add(2, LoadR(3500))
    return s, 2.4, [(0.3, on(3, LoadMotor(1200))), (0.3, on(3, LoadMotor(1200)))], {}


@scenario('L7', '3 kW of electronics without power-factor correction plus 3 kW of heaters', 'Loads on battery')
def L7():
    s = base(); s.add(3, LoadR(3000))
    return s, 1.0, [(0.2, on(2, LoadRect(3000)))], dict(thd=(0.7, 1.0), thd_limit=8.0)


@scenario('L8', 'Output 3 overloaded to 150% (9 kW) with 6 kW on the others', 'Loads on battery')
def L8():
    s = base(); s.add(1, LoadR(2500)); s.add(2, LoadR(3500))
    return s, 3.0, [(0.3, on(3, LoadR(9000)))], dict(expect='shed3')


@scenario('L9', 'Short circuit on output 2 with 2.5 kW on output 1 and 3 kW on output 3', 'Loads on battery')
def L9():
    s = base(); s.add(1, LoadR(2500)); s.add(3, LoadR(3000))
    return s, 1.0, [(0.3, on(2, LoadR(52900 / 0.1)))], dict(expect='clear', gap_limit=0.4)


@scenario('L10', '5 kW switched on and off every 100 ms for 2 seconds', 'Loads on battery')
def L10():
    s = base(); s.add(1, LoadR(2000)); ld = LoadR(5000); ld.on = False; s.add(3, ld)
    ev = []
    for k in range(10):
        ev.append((0.3 + 0.2 * k, setattr_load(ld, True))); ev.append((0.4 + 0.2 * k, setattr_load(ld, False)))
    return s, 2.5, ev, {}


def setattr_load(ld, val):
    def f(s): ld.on = val
    return f


@scenario('L11', 'Start from cold into 6 kW already connected', 'Loads on battery')
def L11():
    s = base(state='start'); s.Vamp = 0.0; s.add(1, LoadR(2500)); s.add(2, LoadR(3500))
    return s, 0.6, [], dict(t_valid=0.15)


@scenario('L12', 'A breaker in the house chops 9.5 kVA of load at the current peak', 'Loads on battery')
def L12(clamp=0.0):
    s = base(params=Params(v_clamp=clamp)); s.add(1, LoadR(2500)); a = LoadRL(3500, 0.9); b = LoadRL(6000, 0.9); s.add(2, a); s.add(3, b)
    return s, 0.8, [(0.4052, off(a)), (0.4052, off(b))], dict(vpk_note=True)


# ------------------------------------------------------------------ solar swings
def _sun(profile):
    def f(t): g = profile(t); return (g, g)
    return f


@scenario('S1', 'Cloud passes: sun falls from full to 20% in 0.3 s and returns, 8 kW load', 'Solar swings')
def S1():
    s = base(irradiance=1.0); s.add(2, LoadR(3000)); s.add(3, LoadR(5000))
    def prof(t):
        if t < 0.6: return 1.0
        if t < 0.9: return 1.0 - 0.8 * (t - 0.6) / 0.3
        if t < 1.5: return 0.2
        if t < 1.8: return 0.2 + 0.8 * (t - 1.5) / 0.3
        return 1.0
    s.Gfun = _sun(prof)
    return s, 2.6, [], {}


@scenario('S2', 'Cloud edge: sun jumps to 125% with a full battery and a 2 kW load', 'Solar swings')
def S2():
    s = base(soc=1.0, irradiance=0.6); s.add(1, LoadR(2000))
    s.Gfun = _sun(lambda t: 0.6 if t < 0.8 else 1.25)
    return s, 2.5, [], {}


@scenario('S3', '10 kW load switched off in full sun with a full battery (nowhere for the solar power to go)', 'Solar swings')
def S3():
    s = base(soc=1.0, irradiance=1.0); a = LoadR(4000); b = LoadR(6000); s.add(2, a); s.add(3, b)
    return s, 2.0, [(0.8, off(a)), (0.8, off(b))], {}


@scenario('S4', '10 kW load switched off in full sun, battery at 60% (battery absorbs it)', 'Solar swings')
def S4():
    s = base(soc=0.6, irradiance=1.0); a = LoadR(4000); b = LoadR(6000); s.add(2, a); s.add(3, b)
    return s, 2.0, [(0.8, off(a)), (0.8, off(b))], {}


@scenario('S5', '12 kW load switched on with full sun and a nearly empty battery (84 V)', 'Solar swings')
def S5():
    s = base(ocv_fix=84.0, irradiance=1.0)
    ev = [(0.8, on(1, LoadR(2500))), (0.8, on(2, LoadR(3500))), (0.8, on(3, LoadR(6000)))]
    return s, 1.8, ev, {}


# ------------------------------------------------------------------ battery events
@scenario('B1', 'A module opens the charge-permit loop during 10 kW charging from the grid', 'Battery events')
def B1():
    s = base(grid=Grid(), want_grid=True); s.add(1, LoadR(2000)); s.add(2, LoadR(2000))
    return s, 3.2, [(2.4, setattr_(None, 'chg_permit', False))], {}


@scenario('B2', 'The battery contactor opens during 10 kW charging from the grid', 'Battery events')
def B2():
    s = base(grid=Grid(), want_grid=True); s.add(1, LoadR(2000)); s.add(2, LoadR(2000))
    return s, 3.2, [(2.4, setattr_(None, 'contactor', False))], dict(expect='nobat')


@scenario('B3', 'The battery contactor opens while the battery alone carries 8 kW', 'Battery events')
def B3():
    s = base(); s.add(2, LoadR(3000)); s.add(3, LoadR(5000))
    return s, 0.8, [(0.4, setattr_(None, 'contactor', False))], dict(expect='stop')


@scenario('B4', 'One of the three battery stages fails at 12 kW', 'Battery events')
def B4():
    s = base(); s.add(1, LoadR(2500)); s.add(2, LoadR(3500)); s.add(3, LoadR(6000))
    return s, 1.2, [(0.4, setattr_(None, 'stages_ok', 2))], dict(expect='shed3')


@scenario('B5', 'Battery falls through the 30% level with 9.5 kW running', 'Battery events')
def B5():
    s = base(soc=0.30004); s.add(1, LoadR(2500)); s.add(2, LoadR(3500)); s.add(3, LoadR(3500))
    return s, 1.6, [], dict(expect='shed2')


# ------------------------------------------------------------------ grid
def _ongrid(grid=None, loads=((1, 2000), (2, 3000), (3, 3000)), **kw):
    s = base(grid=grid or Grid(), want_grid=True, **kw)
    for o, w in loads: s.add(o, LoadR(w))
    return s


@scenario('G1', 'Grid connects, charges at 10 kW, then is cut cleanly at the meter', 'Grid')
def G1():
    s = _ongrid()
    return s, 3.6, [(2.6037, gridstate('open'))], {}


@scenario('G2', 'Grid cut upstream: the neighbours (2 ohms of load) are still on the line', 'Grid')
def G2():
    g = Grid(r_nb=2.0); s = _ongrid(g)
    return s, 3.6, [(2.6012, gridstate('open'))], {}


@scenario('G3', 'Grid line shorted to zero (fault close by)', 'Grid')
def G3():
    s = _ongrid()
    return s, 3.6, [(2.6085, gridstate('short'))], {}


@scenario('G4', 'Brownout: grid sags to 150 V for one second, then recovers', 'Grid')
def G4():
    s = _ongrid()
    return s, 5.5, [(2.6, gridstate('ok', 150 / 230)), (3.6, gridstate('ok', 1.0))], {}


@scenario('G5', 'Surge: grid rises to 280 V for half a second', 'Grid')
def G5():
    s = _ongrid()
    return s, 5.0, [(2.6, gridstate('ok', 280 / 230)), (3.1, gridstate('ok', 1.0))], {}


@scenario('G6', 'Grid swings slowly between 180 V and 260 V while charging', 'Grid')
def G6():
    g = Grid(); g.vfun = lambda t: 220 + 40 * sin(TWO_PI * 0.5 * t)
    s = _ongrid(g)
    return s, 6.0, [], dict(expect='stay')


@scenario('G7', 'Eight grid cuts in twelve seconds, at random points and of random kinds', 'Grid')
def G7():
    g = Grid(r_nb=2.0); s = _ongrid(g); r = random.Random(7); ev = []; t = 2.5
    for k in range(8):
        kind = r.choice(['open', 'short', 'open']); dur = r.uniform(0.05, 0.6)
        ev.append((t + r.uniform(0, 0.02), gridstate(kind))); ev.append((t + dur, gridstate('ok')))
        t += dur + r.uniform(0.5, 1.6)
    return s, 13.0, ev, {}


@scenario('G8', 'Small generator (5 kVA, soft and slow): connect, charge within a 20 A limit, load steps', 'Grid')
def G8():
    g = Grid(v=235, f=51.0, R=1.0, L=3e-3, droop_hz=2.0, droop_v=0.05, p_rated=5000)
    s = _ongrid(g, loads=((1, 1000),), params=Params(i_grid_lim=20.0, v_lo=160.0, v_hi=270.0, f_lo=42.0, f_hi=58.0))
    a = LoadR(2500)
    return s, 6.0, [(3.0, on(2, a)), (4.5, off(a))], dict(expect='stay', ilim=20.0)


@scenario('G9', 'Grid cut in the middle of an air conditioner start', 'Grid')
def G9():
    g = Grid(r_nb=2.0); s = _ongrid(g, loads=((1, 2000), (2, 3000)))
    return s, 3.8, [(2.6, on(3, LoadMotor(1200))), (2.68, gridstate('open'))], {}


@scenario('G10', 'Grid returns at 49 Hz and 245 V after an outage', 'Grid')
def G10():
    g = Grid(v=245, f=49.0); g.state = 'open'; s = _ongrid(g)
    return s, 4.0, [(0.5, gridstate('ok'))], dict(expect='connect')


@scenario('G11', 'Grid cut with a nearly empty battery (84 V) and 9.5 kW running', 'Grid')
def G11():
    s = _ongrid(Grid(r_nb=2.0), loads=((1, 2500), (2, 3500), (3, 3500)), ocv_fix=84.0)
    return s, 3.6, [(2.6, gridstate('open'))], {}


@scenario('G12', 'Inverter helping a 3 A grid limit (feeding the bus while connected), then the grid opens at the meter', 'Grid')
def G12():
    s = _ongrid(Grid(), loads=((1, 2000), (2, 3000), (3, 3000)), params=Params(i_grid_lim=3.0, assist=True))
    return s, 4.2, [(3.0, gridstate('open'))], dict(expect='detect')
