"""A full day in a Nigerian climate: room, inverter, battery, heat and humidity, in 5 second steps.

Climate figures are rounded monthly values from public climate tables (see README). They are
typical days, not records, except where a case says so.
"""
import numpy as np
import losses as L
import network as N

DT = 5.0

# name, outdoor low and high (C), dew point at dawn and mid-afternoon (C), sun strength, air density, filter airflow
CLIMATES = dict(
    lagos_rain=("Lagos, rainy season (June to July)", 24.0, 28.5, 23.5, 24.5, 0.55, 1.00, 1.0),
    lagos_hot=("Lagos, hottest month (March)", 26.0, 33.0, 24.5, 25.5, 0.85, 1.00, 1.0),
    kano_hot=("Kano, hot season (April), typical day", 24.0, 40.0, 8.0, 6.0, 1.00, 0.95, 1.0),
    north_record=("Northern record day (44 °C), filter half blocked", 29.0, 44.0, 8.0, 5.0, 1.00, 0.95, 0.6),
    harmattan=("Kano, Harmattan (January), dusty filter", 13.0, 30.0, 0.0, -2.0, 0.80, 0.95, 0.6),
    jos_rain=("Jos plateau at 1,200 m, rainy season", 17.0, 25.0, 16.5, 17.5, 0.60, 0.87, 1.0),
)

# hour, kW: a heavy household day (about 89 kWh), with an evening cooking peak
LOAD = [(0, 2.2), (6, 2.2), (6.5, 4.5), (8, 4.5), (8.5, 2.5), (12, 2.5), (12.5, 3.5), (14, 3.5), (14.5, 2.5),
        (17, 2.5), (17.5, 5.0), (19, 5.0), (19.5, 9.0), (20.5, 9.0), (20.6, 12.0), (21.1, 12.0), (21.2, 6.0),
        (22.5, 6.0), (23, 3.0), (24, 3.0)]
GRID_BLOCKS = [(2.0, 5.0), (11.0, 13.0), (20.0, 23.0)]       # eight hours of supply in three blocks

OCV_SOC = np.array([0.0, 0.05, 0.10, 0.30, 0.50, 0.70, 0.90, 0.98, 1.0])
OCV_V = 32 * np.array([2.90, 3.12, 3.20, 3.25, 3.29, 3.31, 3.33, 3.40, 3.50])
AH = 280.0
R_PACK = 0.020                 # 32 cells at about 0.6 mOhm plus links
C_PACK = 32 * 5.49 * 1000.0    # J/K
G_PACK = 11.0                  # W/K to the room, natural convection from four modules


def psat(t):
    """Saturation vapour pressure (hPa), Magnus formula."""
    return 6.112 * np.exp(17.62 * t / (243.12 + t))


def dew_point(t, rh):
    g = np.log(rh / 100.0) + 17.62 * t / (243.12 + t)
    return 243.12 * g / (17.62 - g)


def rh_at(t_surface, t_dew):
    return 100.0 * psat(t_dew) / psat(t_surface)


def outdoor(hour, lo, hi):
    """Coolest at 06:00, warmest at 15:00."""
    if 6 <= hour <= 15:
        x = (hour - 6) / 9.0
        return lo + (hi - lo) * 0.5 * (1 - np.cos(np.pi * x))
    x = ((hour - 15) % 24) / 15.0
    return hi - (hi - lo) * 0.5 * (1 - np.cos(np.pi * x))


def run(key, grid_blocks=GRID_BLOCKS, room_ua=60.0, load_scale=1.0, soc0=0.6, fans_ok=True, days=2, stored=False):
    """Returns logged arrays for the last day. The first day settles the temperatures.

    stored=True: everything switched off (before commissioning, or a long absence).
    """
    name, lo, hi, dp_dawn, dp_noon, sun_k, dens, filt = CLIMATES[key]
    unit = N.Unit(flow=filt, density=dens, fans=fans_ok)
    lh = np.array([h for h, _ in LOAD]); lk = np.array([k for _, k in LOAD])
    n = int(24 * 3600 / DT)
    t_room = outdoor(0, lo, hi) + 2.0
    T = unit.blank(t_room)
    t_cell = t_room; t_cell_idle = t_room; t_box_off = t_room
    soc = soc0
    fan_high = False
    life_rail = 0.0; life_lv = 0.0
    log = {k: np.zeros(n) for k in ("h", "t_out", "t_room", "t_dew", "t_sink", "tj", "tx", "cap", "t_cell", "p_load",
                                    "p_pv", "p_bat", "p_loss", "soc", "grid", "rh_inv", "rh_bat", "rh_bat_idle",
                                    "rh_inv_off", "over", "flow", "p_served")}
    for day in range(days):
        for k in range(n):
            hour = k * DT / 3600.0
            t_out = outdoor(hour, lo, hi)
            sun = max(0.0, np.sin(np.pi * (hour - 6.5) / 12.0)) if 6.5 < hour < 18.5 else 0.0
            x = (t_out - lo) / (hi - lo)
            t_dew = min(dp_dawn + (dp_noon - dp_dawn) * x, t_out)
            grid = any(a <= hour < b for a, b in grid_blocks)
            p_load = 0.0 if stored else float(np.interp(hour, lh, lk)) * 1000.0 * load_scale
            if stored:
                sun_k_eff = 0.0
            else:
                sun_k_eff = sun_k
            # solar: 9.9 kW of panels, hotter cells give less
            t_panel = t_out + 28.0 * sun * sun_k
            pv_avail = 9900.0 * sun * sun_k_eff * (1 - 0.0035 * (t_panel - 25.0)) * 0.92
            v_pv = 9 * 41.9 * (1 - 0.0028 * (t_panel - 25.0))
            ocv = float(np.interp(soc, OCV_SOC, OCV_V))
            room_chg = 0.0 if soc >= 0.998 else min(12900.0, 600.0 + 12300.0 * min(1.0, (1.0 - soc) / 0.05))
            if grid:
                served = p_load
                pv_used = min(pv_avail * 0.985, room_chg)
                want = 0.0 if soc >= 0.998 else min(10000.0, room_chg - pv_used)
                grid_chg = max(0.0, min(want, 63.0 * 230.0 - p_load))
                p_bat = -(pv_used + grid_chg)
                i_b = grid_chg / 0.975 / 230.0
                op = dict(vb=ocv, p_bat=p_bat, i_bridge=i_b, i_out=p_load / 230.0, i_grid=i_b + p_load / 230.0,
                          running=i_b > 0.05)      # the bridge is stopped while the grid feeds the loads alone
            else:
                served = p_load
                if soc < 0.03:
                    served = 0.0
                elif soc < 0.10:
                    served = min(p_load, 800.0)
                elif soc < 0.30:
                    served = 0.7 * p_load
                need = served * 1.022 + 90.0
                pv_used = min(pv_avail * 0.985, need + room_chg)
                p_bat = need - pv_used
                i_b = served / 230.0
                op = dict(vb=ocv, p_bat=p_bat, i_bridge=i_b, i_out=i_b, i_grid=0.0, running=served > 0.0)
            i_bat = p_bat / ocv / 0.975 if p_bat > 0 else p_bat * 0.975 / ocv
            vb = min(max(ocv - i_bat * R_PACK, 80.0), 117.0)
            op["vb"] = vb
            op["pv"] = [(pv_used / 0.985 / 2, v_pv)] * 2 if pv_used > 1 else []
            # fans: slow when cool, full when warm
            hot = max(float(np.max(T["zone"])), T["tx"] - 15.0)
            if fans_ok:
                fan_high = hot > 50.0 or (fan_high and hot > 44.0)
                unit.fan_speed = 1.0 if fan_high else 0.45
                unit.flow = filt * unit.fan_speed
            q = unit.step(T, op, t_room, DT)
            if stored:
                q = dict(q, total=0.0); i_bat = 0.0
            soc = min(1.0, max(0.0, soc - i_bat * DT / 3600.0 / AH))
            # battery and room
            p_cell = i_bat * i_bat * R_PACK
            t_cell += DT * (p_cell - G_PACK * (t_cell - t_room)) / C_PACK
            t_cell_idle += DT * (-G_PACK * (t_cell_idle - t_room)) / C_PACK
            t_box_off += DT * (t_room - t_box_off) / 1400.0
            t_room += DT * (room_ua * (t_out + 3.0 * sun * sun_k - t_room) + q["total"] + p_cell) / 4.0e5
            if day == days - 1:
                m = unit.margins(T)
                life_rail += DT / 3600.0 / (3000.0 * 2 ** ((105.0 - T["cap"]) / 10.0))
                life_lv += DT / 3600.0 / (3000.0 * 2 ** ((105.0 - T["cap_lv"]) / 10.0))
                for name_, val in (("h", hour), ("t_out", t_out), ("t_room", t_room), ("t_dew", t_dew),
                                   ("t_sink", float(np.max(T["zone"]))),
                                   ("tj", max(T["tj_lv"], T["tj_hv"], T["tj_igbt"], T["tj_fw"])), ("tx", T["tx"] + 10.0),
                                   ("cap", T["cap"]), ("t_cell", t_cell), ("p_load", p_load), ("p_pv", pv_used),
                                   ("p_bat", p_bat), ("p_loss", q["total"]), ("soc", soc), ("grid", float(grid)),
                                   ("rh_inv", rh_at(t_room + (0.0 if stored else 1.0), t_dew)), ("rh_bat", rh_at(t_cell, t_dew)),
                                   ("rh_bat_idle", rh_at(t_cell_idle, t_dew)), ("rh_inv_off", rh_at(t_box_off, t_dew)),
                                   ("over", float(min(m.values()) < 0)), ("flow", unit.flow), ("p_served", served)):
                    log[name_][k] = val
    log["name"] = name
    log["life_rail_years"] = 1.0 / (life_rail * 365.0)
    log["life_lv_years"] = 1.0 / (life_lv * 365.0)
    return log


def warm_up_time(t_part, t_air, t_dew, tau_s, margin=1.0):
    """Seconds until a cold part in warm humid air is 'margin' kelvin above the dew point."""
    target = t_dew + margin
    if t_part >= target:
        return 0.0
    if t_air <= target:
        return float("inf")
    return -tau_s * np.log((t_air - target) / (t_air - t_part))
