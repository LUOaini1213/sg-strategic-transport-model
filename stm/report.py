"""Fill docs/*.template.md with numbers from results/ and config/.

Placeholders look like {{name}}. A placeholder without a value is an error, so a number cannot be typed into the
README by hand and silently go stale; tests/test_report.py regenerates both documents and compares them with the
committed files.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
RES = REPO / "results"
DOCS = REPO / "docs"
TARGETS = {"README.template.md": REPO / "README.md", "validation_report.template.md": DOCS / "validation_report.md",
           "survey_design.template.md": DOCS / "survey_design.md",
           "land_use_transport_note.template.md": DOCS / "land_use_transport_note.md"}


def i(v) -> str:
    return f"{float(v):,.0f}"


def f(v, nd=2) -> str:
    return f"{float(v):,.{nd}f}"


def pct(v, nd=1) -> str:
    return f"{100 * float(v):.{nd}f}%"


def pts(v, nd=1) -> str:
    """Percentage points with sign."""
    return f"{float(v) * 100:+.{nd}f}"


def g(v, nd=3) -> str:
    return f"{float(v):.{nd}g}"


def sm(v, nd=1) -> str:
    """Singapore dollars shown in millions."""
    return f"{float(v) / 1e6:,.{nd}f}"


def pp(v, nd=1) -> str:
    """A share shown as percentage points, with sign."""
    return f"{float(v) * 100:+.{nd}f}"


def table(header, rows) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def _label_rows(cfg: dict, prefix: str = ""):
    rows = []
    for k, v in cfg.items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict) and "label" in v:
            val = v.get("value", "")
            if isinstance(val, dict):
                val = "; ".join(f"{a}: {b}" for a, b in val.items())
            elif isinstance(val, list):
                val = ", ".join(str(x) for x in val)
            rows.append([f"`{prefix}{k}`", str(val).replace("|", "/"), v["label"],
                         v.get("note", "").replace("|", "/")])
        elif isinstance(v, dict):
            rows += _label_rows(v, prefix=f"{prefix}{k}.")
    return rows


def context() -> dict:
    s = json.loads((RES / "summary.json").read_text(encoding="utf-8"))
    sf = json.loads((RES / "sioux_falls_check.json").read_text(encoding="utf-8"))
    cfg = json.loads((REPO / "config" / "model.json").read_text(encoding="utf-8"))
    mut_p = RES / "mutation_report.json"
    mut = json.loads(mut_p.read_text(encoding="utf-8")) if mut_p.exists() else None
    c = {}
    z, gen, net = s["zones"], s["generation"], s["network"]
    c.update(n_zones=i(z["n"]), zones_with_residents=i(z["with_residents"]), n_pa=i(z["planning_areas"]),
             commuters=i(gen["commuters_daily"]), census_employed=i(gen["census_employed_residents"]),
             commuter_share=pct(gen["commuters_daily"] / gen["census_employed_residents"]),
             attendance=g(gen["attendance_factor"]), phf=pct(gen["peak_hour_share"]),
             peak_trips=i(gen["am_peak_hour_trips"]), zones_p=i(gen["zones_with_productions"]),
             zones_a=i(gen["zones_with_attractions"]),
             road_nodes=i(net["road_nodes"]), road_links=i(net["road_links"]), connectors=i(net["connectors"]),
             road_km=i(net["road_km_directed"]), lanes_tag=pct(net["lanes_from_tag_share"], 0),
             speed_tag=pct(net["speed_from_tag_share"], 0))
    dc = s["distribution_commute"]
    c.update(dc_a=f(dc["a"], 3), dc_b=f(dc["b_per_km"], 4), dc_r2=f(dc["r2_cells"], 3), dc_srmse=f(dc["srmse_cells"], 3),
             dc_r2_nodist=f(dc["r2_cells_no_distance"], 3), dc_srmse_nodist=f(dc["srmse_cells_no_distance"], 3),
             dc_cells=i(dc["cells"]), dc_mean=f(dc["mean_km_model_zone_level"], 1),
             dc_cell_census=f(dc["mean_km_cell_level_census"], 2), dc_cell_model=f(dc["mean_km_cell_level_model"], 2),
             dc_cr=f(dc["coincidence_ratio_cell_level"], 3), dc_intra=pct(dc["intrazonal_share_model"]))
    b = s["distribution_bus"]
    cal, val, tr = b["calibration"], b["validation"], b["transfer_to_commute"]
    c.update(bus_a=f(b["a"], 3), bus_b=f(b["b_per_km"], 3), bus_bexp=f(b["exponential_b_per_km"], 3),
             bus_hour=b["am_peak_hour"], bus_stop_mean=f(b["stop_to_stop_straight_line_mean_km_july"], 1),
             tr_r2=f(tr["r2_cells"], 3), tr_srmse=f(tr["srmse_cells"], 3), tr_mean=f(tr["mean_km_model_zone_level"], 1),
             tr_mean_drop=pct(1 - tr["mean_km_model_zone_level"] / dc["mean_km_model_zone_level"], 0))
    for key, d in (("cal", cal), ("val", val)):
        c.update({f"{key}_trips": i(d["trips_per_hour"]), f"{key}_mean_obs": f(d["mean_km_observed"], 2),
                  f"{key}_mean_mod": f(d["mean_km_model"], 2), f"{key}_mean_exp": f(d["mean_km_model_exponential"], 2),
                  f"{key}_cr": f(d["coincidence_ratio"], 3), f"{key}_cr_exp": f(d["coincidence_ratio_exponential"], 3),
                  f"{key}_intra_obs": pct(d["intrazonal_share_observed"]), f"{key}_intra_mod": pct(d["intrazonal_share_model"]),
                  f"{key}_r2z": f(d["r2_zone_pairs"], 3), f"{key}_pairs": i(d["pa_pairs"]),
                  f"{key}_geh5": pct(d["geh_lt5_share_pa_pairs"], 0), f"{key}_geh10": pct(d["geh_lt10_share_pa_pairs"], 0),
                  f"{key}_r2pa": f(d["r2_pa_pairs"], 3), f"{key}_r2pa_inter": f(d["r2_pa_pairs_excluding_intra_pa"], 3),
                  f"{key}_geh5_100": pct(d["geh_lt5_share_pa_pairs_over_100"], 0), f"{key}_pairs_100": i(d["pa_pairs_over_100"])})
    pt = s["pt_network"]
    c.update(st_base=i(pt["stations_base"]), st_jrl=i(pt["stations_with_jrl"]),
             rail_faster=pct(pt["rail_faster_share_of_commuters_base"], 0),
             jrl_osm=i(len(pt["jrl_positions_from_osm"])))
    m = s["mode_choice"]
    p = m["params"]
    c.update({f"mc_{k}": f(v, 4 if abs(v) < 0.1 else 3) for k, v in p.items()})
    c.update(mc_conv="yes" if m["converged"] else "NO", mc_car_mod=pct(m["share_model"]["car"]),
             mc_car_obs=pct(m["share_census_residence"]["car"]), mc_pt_mod=pct(m["share_model"]["pt"]),
             mc_pt_obs=pct(m["share_census_residence"]["pt"]), mc_oth_mod=pct(m["share_model"]["other"]),
             mc_oth_obs=pct(m["share_census_residence"]["other"]),
             mc_res_mae=f(m["residence_mae_share_points"], 1), mc_work_mae=f(m["workplace_mae_share_points"], 1),
             mc_res_r2=f(m["residence_r2_car_share"], 2), mc_work_r2=f(m["workplace_r2_car_share"], 2),
             mc_hold_n=i(m["holdout_cells"]), mc_hold_r2car=f(m["holdout_r2_car_share"], 2),
             mc_hold_r2pt=f(m["holdout_r2_pt_share"], 2), mc_hold_maecar=f(m["holdout_weighted_mae_car_points"], 1),
             mc_hold_maept=f(m["holdout_weighted_mae_pt_points"], 1),
             mc_base_r2car=f(m["holdout_baseline_r2_car_share"], 2), mc_base_r2pt=f(m["holdout_baseline_r2_pt_share"], 2),
             mc_base_maecar=f(m["holdout_baseline_weighted_mae_car_points"], 1),
             mc_base_maept=f(m["holdout_baseline_weighted_mae_pt_points"], 1),
             mc_two_r2car=f(m["holdout_two_margin_baseline_r2_car_share"], 2),
             mc_two_r2pt=f(m["holdout_two_margin_baseline_r2_pt_share"], 2),
             mc_two_maecar=f(m["holdout_two_margin_baseline_weighted_mae_car_points"], 1),
             mc_two_maept=f(m["holdout_two_margin_baseline_weighted_mae_pt_points"], 1))
    prof = pd.read_csv(RES / "mode_choice_time_profile.csv")
    best = prof[prof.estimated].iloc[0]
    c["profile_table"] = table(
        ["b_time (per min)", "", "log-likelihood minus maximum", "West residents' PT share, 2030 without JRL",
         "with JRL", "JRL effect (points)", "JRL effect on car trips/h"],
        [[f(r.b_time, 4), "estimated" if r.estimated else "fixed", i(r.log_likelihood - best.log_likelihood),
          pct(r.west_pt_share_dm), pct(r.west_pt_share_ds), f(r.jrl_change_west_pt_share_points, 2),
          i(r.jrl_change_car_trips_per_hour)] for r in prof.itertuples()])
    c["jrl_pts_lo"] = f(prof.jrl_change_west_pt_share_points.min(), 2)
    c["jrl_pts_hi"] = f(prof.jrl_change_west_pt_share_points.max(), 2)
    c["jrl_pts_est"] = f(best.jrl_change_west_pt_share_points, 2)
    c["ll_drop_003"] = i(best.log_likelihood - prof[prof.b_time.round(4) == -0.03].log_likelihood.iloc[0])
    a = s["assignment"]
    for k, short in (("base_2020", "base"), ("dm_2030", "dm"), ("ds_2030_jrl", "ds")):
        c.update({f"as_{short}_it": i(a[k]["iterations"]), f"as_{short}_gap": f"{a[k]['relative_gap']:.1e}",
                  f"as_{short}_gap2": f"{a[k]['relative_gap_recomputed']:.1e}", f"as_{short}_q": i(a[k]["car_trips_per_hour"]),
                  f"as_{short}_vht": i(a[k]["vehicle_hours"]), f"as_{short}_vkt": i(a[k]["vehicle_km"])})
    tb = a["base_2020"]["at_reference_gap"]
    c.update(cfg_rgap_ref=f"{tb['gap']:.0e}", tight_it_ref=i(tb["iteration"]), tight_share=pct(tb["share_links_differing"]),
             tight_max=i(tb["max_abs_flow_diff_pcu"]), tight_vc_links=i(tb["links_vc_differing_0_05_or_more"]))
    c["tightness_table"] = table(
        ["Scenario", "iteration reaching the reference gap", "final iteration",
         "links differing from the final flows by more than max(10 pcu/h, 2%)", "largest difference (pcu/h)",
         "links differing by 0.05+ in V/C"],
        [[n.replace("_", " "), i(a[n]["at_reference_gap"]["iteration"]), i(a[n]["iterations"]),
          pct(a[n]["at_reference_gap"]["share_links_differing"]), i(a[n]["at_reference_gap"]["max_abs_flow_diff_pcu"]),
          i(a[n]["at_reference_gap"]["links_vc_differing_0_05_or_more"])] for n in ("base_2020", "dm_2030", "ds_2030_jrl")])
    r = s["road"]
    vb = r["share_km_by_vc_bin"]
    c["vc_table"] = table(["Scenario"] + [f"V/C {x}" for x in r["vc_bins"]],
                          [[n.replace("_", " ")] + [pct(x) for x in vb[n]] for n in ("base_2020", "dm_2030", "ds_2030_jrl")])
    c.update(vc_over085_base=pct(vb["base_2020"][2] + vb["base_2020"][3]), vc_over1_base=pct(vb["base_2020"][3]),
             west_km=i(r["west_km"]), west_vc_base=f(r["west_mean_vc_base"], 3), west_vc_dm=f(r["west_mean_vc_dm"], 3),
             west_vc_ds=f(r["west_mean_vc_ds"], 3), west_085_base=f(r["west_km_vc_over_0_85_base"], 1),
             west_085_dm=f(r["west_km_vc_over_0_85_dm"], 1), west_085_ds=f(r["west_km_vc_over_0_85_ds"], 1),
             west_down=i(r["west_links_vc_down_by_0_05_ds_vs_dm"]), west_up=i(r["west_links_vc_up_by_0_05_ds_vs_dm"]))
    vc = pd.read_csv(RES / "vc_by_class_base.csv")
    order = ["motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link",
             "secondary_link", "tertiary_link"]
    vc = vc.set_index("highway").loc[[o for o in order if o in set(vc.highway)]]
    c["vc_class_table"] = table(["OSM class", "km (directed)", "mean V/C (km-weighted)", "km with V/C > 0.85",
                                 "km with V/C > 1.0", "mean speed (km/h, flow-weighted)"],
                                [[k, i(v.km), f(v.mean_vc_km_weighted, 2), pct(v.share_km_vc_over_0_85),
                                  pct(v.share_km_vc_over_1), f(v.mean_speed_kmh_flow_weighted, 0)] for k, v in vc.iterrows()])
    mw_speed = vc.loc["motorway", "mean_speed_kmh_flow_weighted"] if "motorway" in vc.index else float("nan")
    c["motorway_speed"] = f(mw_speed, 0)
    c["primary_speed"] = f(vc.loc["primary", "mean_speed_kmh_flow_weighted"], 0)
    sl = pd.read_csv(RES / "screenlines.csv")
    c["screenline_table"] = table(["Screenline", "Scenario", "links", "assigned eastbound", "OD demand crossing eastbound",
                                   "assigned westbound", "OD demand crossing westbound"],
                                  [[x.screenline, x.scenario.replace("_", " "), x.links_crossing, i(x.assigned_eastbound),
                                    i(x.demand_crossing_eastbound), i(x.assigned_westbound), i(x.demand_crossing_westbound)]
                                   for x in sl.itertuples()])
    sc = s["scenario_2030"]
    t = sc["tengah"]
    ms = sc["mode_shares"]
    c.update(tg_homes=i(t["homes"]), tg_pop=i(t["population"]), tg_comm=i(t["commuters"]), tg_jobs=i(t["tengah_jobs_attracted"]),
             tg_per_res=f(t["commuters_per_resident_west"], 3), comm_2030=i(sc["commuters_daily_2030"]),
             jrl_dt_tengah=f(sc["jrl_mean_pt_time_change_min_tengah_commuters"], 1),
             jrl_dt_west=f(sc["jrl_mean_pt_time_change_min_west_commuters"], 1),
             jrl_save5=pct(sc["jrl_share_west_commuters_saving_5min_or_more"], 0))
    for n, short in (("base_2020", "base"), ("dm_2030", "dm"), ("ds_2030_jrl", "ds")):
        for grp in ("all", "west_residents"):
            for mode in ("car", "pt", "other"):
                c[f"ms_{short}_{grp}_{mode}"] = pct(ms[n][grp][mode])
        c[f"ms_{short}_q"] = i(ms[n]["car_trips_per_hour"])
    for n, short in (("dm_2030", "dm"), ("ds_2030_jrl", "ds")):
        for mode in ("car", "pt", "other"):
            c[f"ms_{short}_tengah_{mode}"] = pct(ms[n]["tengah_residents"][mode])
    c["jrl_west_pt_pts"] = pts(ms["ds_2030_jrl"]["west_residents"]["pt"] - ms["dm_2030"]["west_residents"]["pt"], 2)
    c["jrl_west_car_pts"] = pts(ms["ds_2030_jrl"]["west_residents"]["car"] - ms["dm_2030"]["west_residents"]["car"], 2)
    c["jrl_tengah_pt_pts"] = pts(ms["ds_2030_jrl"]["tengah_residents"]["pt"] - ms["dm_2030"]["tengah_residents"]["pt"], 2)
    c["jrl_car_trips"] = i(ms["ds_2030_jrl"]["car_trips_per_hour"] - ms["dm_2030"]["car_trips_per_hour"])
    c["tengah_car_trips"] = i(ms["dm_2030"]["car_trips_per_hour"] - ms["base_2020"]["car_trips_per_hour"])
    # the background factor multiplies every commuter car trip, so divide it out to get the trips mode choice moved
    bg = cfg["assignment"]["background_factor"]["value"]
    c["jrl_car_trips_commute"] = i((ms["ds_2030_jrl"]["car_trips_per_hour"] - ms["dm_2030"]["car_trips_per_hour"]) / bg)
    c["tengah_car_trips_commute"] = i((ms["dm_2030"]["car_trips_per_hour"] - ms["base_2020"]["car_trips_per_hour"]) / bg)
    wm = pd.read_csv(RES / "scenario_mode_share_west.csv")
    wm = wm[wm.commuters_ds_2030_jrl > 0].sort_values("commuters_ds_2030_jrl", ascending=False)
    c["west_mode_table"] = table(["Planning area (West Region)", "commuters 2030", "PT 2020", "PT 2030 without JRL",
                                  "PT 2030 with JRL", "change with JRL (points)"],
                                 [[x.planning_area.title(), i(x.commuters_ds_2030_jrl),
                                   pct(x.pt_base_2020) if x.commuters_base_2020 > 0 else "-", pct(x.pt_dm_2030),
                                   pct(x.pt_ds_2030_jrl), pts(x.pt_ds_2030_jrl - x.pt_dm_2030, 2)] for x in wm.itertuples()])
    j = s["junctions"]
    ex = j["example"]
    chk = ex["checks"]
    c.update(jn=i(j["junctions_in_west"]), jappr=i(j["approaches"]), jgf_med=f(j["median_junction_gf_dm_vs_base"], 3),
             jgf_max=f(j["max_junction_gf_dm_vs_base"], 2))
    names = [x if x else "(unnamed link)" for x in ex["approaches"]]
    c["junction_name"] = " / ".join(sorted({x for x in ex["approaches"] if x}))
    c["junction_xy"] = f"{ex['xy'][0]:,.0f} E, {ex['xy'][1]:,.0f} N (SVY21)"
    rows = []
    for k, nm in enumerate(names):
        rows.append([nm, i(chk["base_2020"]["approach_flow"][k]), i(chk["dm_2030"]["approach_flow"][k]),
                     f(chk["dm_2030"]["growth_factor"][k], 3), i(chk["ds_2030_jrl"]["approach_flow"][k]),
                     f(chk["ds_2030_jrl"]["growth_factor"][k], 3)])
    c["junction_table"] = table(["Approach", "2020 base (pcu/h)", "2030 without JRL", "growth factor",
                                 "2030 with JRL", "growth factor"], rows)
    c["junction_check_table"] = table(
        ["", "Y (sum of critical ratios)", "cycle (s)", "highest degree of saturation X", "approaches over X = 0.9"],
        [[n.replace("_", " "), f(chk[n]["Y"], 3), f(chk[n]["cycle_s"], 0), f(chk[n]["max_X"], 3),
          i(chk[n]["approaches_over_practical_X"])] for n in ("base_2020", "dm_2030", "ds_2030_jrl")])
    c.update(sf_obj=f(sf["published_objective_1e5"], 8), sf_obj_pub=f(sf["published_flows_objective_1e5"], 8),
             sf_gap_pub=("below 1e-12 in absolute value" if abs(sf["published_flows_relative_gap"]) < 1e-12
                         else f"{sf['published_flows_relative_gap']:.1e}"),
             sf_bfw6_it=i(sf["bfw_1e-06"]["iterations"]), sf_bfw6_gap=f"{sf['bfw_1e-06']['relative_gap']:.1e}",
             sf_bfw6_obj=f(sf["bfw_1e-06"]["objective_1e5"], 6), sf_bfw6_rel=f"{sf['bfw_1e-06']['objective_rel_diff']:.1e}",
             sf_bfw6_maxrel=pct(sf["bfw_1e-06"]["max_rel_flow_diff"], 2), sf_bfw6_maxabs=f(sf["bfw_1e-06"]["max_abs_flow_diff"], 1),
             sf_bfw4_it=i(sf["bfw_1e-04"]["iterations"]), sf_fw4_it=i(sf["fw_1e-04"]["iterations"]),
             sf_bfw4_maxrel=pct(sf["bfw_1e-04"]["max_rel_flow_diff"], 2), sf_fw4_maxrel=pct(sf["fw_1e-04"]["max_rel_flow_diff"], 2),
             sf_tstt=i(sf["published_tstt"]), sf_bfw6_tstt=i(sf["bfw_1e-06"]["tstt"]))
    if mut:
        c.update(mut_killed=i(mut["killed"]), mut_total=i(mut["total"]), mut_killed_ns=i(mut["killed_without_snapshot"]),
                 tests=i(mut["tests_collected"]))
        c["mutation_table"] = table(["Mutant", "File", "Deliberate bug", "Result (full suite)", "Without snapshot tests"],
                                    [[m_["id"], f"`{m_['file']}`", m_["what"], "killed" if m_["killed"] else "SURVIVED",
                                      "killed" if m_["killed_without_snapshot"] else "survived"]
                                     for m_ in mut["mutants"]])
        c["mutation_survivors"] = ("none" if mut["killed"] == mut["total"] else
                                   "; ".join(f"{m_['id']}: {m_.get('equivalent', 'not explained')}"
                                             for m_ in mut["mutants"] if not m_["killed"]))
    else:
        c.update(mut_killed="(not run)", mut_total="(not run)", mut_killed_ns="(not run)", tests="(not counted)",
                 mutation_table="(mutation testing not run yet)", mutation_survivors="(not run)")
    mc, pc, ac, sc_, jc = cfg["mode_choice"], cfg["pt"], cfg["assignment"], cfg["scenario_2030"], cfg["junction"]
    c.update(cfg_persons=g(sc_["persons_per_home"]["value"]), cfg_terminal=g(mc["car_terminal_min"]["value"]),
             cfg_walk_w=f(pc["walk_weight"]["value"], 1), cfg_wait_w=f(pc["wait_weight"]["value"], 1),
             cfg_occ=g(ac["car_occupancy"]["value"]), cfg_bg=g(ac["background_factor"]["value"]),
             cfg_alpha=g(ac["bpr_alpha"]["value"]), cfg_beta=g(ac["bpr_beta"]["value"]),
             cfg_sat=i(jc["saturation_flow_pcu_per_lane"]["value"]), cfg_lost=g(jc["lost_time_per_phase_s"]["value"]),
             cfg_conn=i(ac["connectors_per_zone"]["value"]), cfg_rgap=f"{ac['rgap_target']['value']:.0e}",
             jrl_n=i(pt["stations_with_jrl"] - pt["stations_base"]))
    c["assumption_table"] = table(["Parameter (config/model.json)", "Value", "Status", "Note / source"],
                                  _label_rows(cfg))
    c["vht_dm_vs_base"] = i(a["dm_2030"]["vehicle_hours"] - a["base_2020"]["vehicle_hours"])
    c["vht_dm_vs_base_pct"] = pct(a["dm_2030"]["vehicle_hours"] / a["base_2020"]["vehicle_hours"] - 1)
    c["comm_growth_pct"] = pct(sc["commuters_daily_2030"] / gen["commuters_daily"] - 1)
    c["car_growth_pct"] = pct(ms["dm_2030"]["car_trips_per_hour"] / ms["base_2020"]["car_trips_per_hour"] - 1)
    c.update(_appraisal_context())
    c.update(_road_context())
    c.update(_survey_context())
    if mut and mut.get("first_run"):
        fr = mut["first_run"]
        c.update(mut_first_killed=i(fr["killed"]), mut_first_total=i(fr["total"]), mut_first_date=fr["date"],
                 mut_first_killed_ns=i(fr["killed_without_snapshot"]),
                 mut_first_survivors=("none" if not fr["survivors"] else
                                      "; ".join(f"{x['id']} ({x['what']})" for x in fr["survivors"])),
                 mut_first_survivors_ns=("none" if not fr["survivors_without_snapshot"] else
                                         "; ".join(f"{x['id']} ({x['what']})"
                                                   for x in fr["survivors_without_snapshot"])))
    else:
        c.update(mut_first_killed="(not run)", mut_first_total="(not run)", mut_first_date="(not run)",
                 mut_first_killed_ns="(not run)", mut_first_survivors="(not run)", mut_first_survivors_ns="(not run)")
    return c


COMPONENTS = {"pt_user_time": "Public-transport users: generalised time (rule of a half)",
              "car_user_time": "Road users: travel time (rule of a half)",
              "car_user_fuel": "Road users: fuel (change in total fuel cost; counted only when demand is fixed)",
              "car_non_fuel_operating": "Car non-fuel operating costs (not perceived by users; net change)",
              "co2": "Tailpipe CO2, at the carbon tax rate"}


def _component_table(r: dict) -> str:
    b, pvs, core = r["annual_benefits_sgd"], r["present_values_sgd"], r["core"]
    return table(
        ["Component (a negative number is a cost)", "S$ million a year", "share of the total",
         f"present value, S$ million ({core['first_benefit_year']}-{core['last_benefit_year']})"],
        [[COMPONENTS[k], sm(b[k], 2), pct(r["annual_shares"][k]), sm(pvs[k], 1)] for k in COMPONENTS]
        + [["**Total**", f"**{sm(b['total'], 2)}**", "100.0%", f"**{sm(core['pvb_sgd'], 1)}**"]])


def _road_context() -> dict:
    rs = json.loads((RES / "road_scheme.json").read_text(encoding="utf-8"))
    r = json.loads((RES / "road_scheme_appraisal.json").read_text(encoding="utf-8"))
    rail = json.loads((RES / "appraisal.json").read_text(encoding="utf-8"))
    rc = json.loads((REPO / "config" / "road_scheme.json").read_text(encoding="utf-8"))
    sel, asg, cw, c0, nw, n0 = (rs["selection"], rs["assignment"], rs["corridor_with"], rs["corridor_without"],
                                rs["network_with"], rs["network_without"])
    q, b, core, sw, d = r["quantities"], r["annual_benefits_sgd"], r["core"], r["switching"], r["distribution"]
    ind = rs["first_round_mode_response"]

    def breakeven(x):
        if x["switching"]["capital_cost_for_bcr_1_sgd"] > 0:
            return f"S$ {sm(x['switching']['capital_cost_for_bcr_1_sgd'], 0)} million"
        return (f"none: the benefits (S$ {sm(x['core']['pvb_sgd'], 0)} million) are below the placeholder running "
                f"cost alone (S$ {sm(x['core']['pv_operating_sgd'], 0)} million)")

    def top_region(x):
        k, val = max(x["distribution"]["by_region"].items(), key=lambda kv: kv[1]["share"])
        return f"{k.title().replace(' Region', '')} ({pct(val['share'], 0)})"

    c = dict(
        rd_road=rs["road_name"], rd_dir=rs["direction"], rd_lanes=i(rs["added_lanes"]), rd_links=i(rs["links"]),
        rd_km=f(rs["directed_km"], 1), rd_lane_km=f(rs["lane_km_added"], 1),
        rd_lanes_min=i(rs["lanes_before_min"]), rd_lanes_max=i(rs["lanes_before_max"]),
        rd_cap_share=pct(rs["capacity_added_share"], 0), rd_thr=f(rc["selection"]["threshold_vc"]["value"], 1),
        rd_sel_km=f(sel["km_over_threshold"], 1), rd_net_km=f(sel["network_km_over_threshold"], 1),
        rd_sel_share=pct(sel["km_over_threshold"] / sel["network_km_over_threshold"], 0),
        rd_sel_other_dir=f(sel["km_over_threshold_other_direction"], 1), rd_runner=sel["runner_up"],
        rd_runner_km=f(sel["runner_up_km_over_threshold"], 1),
        rd_it=i(asg["iterations"]), rd_gap=f"{asg['relative_gap']:.1e}", rd_gap2=f"{asg['relative_gap_recomputed']:.1e}",
        rd_q=i(asg["car_trips_per_hour"]), rd_tstt=i(-asg["total_travel_time_change_vehicle_hours"]),
        rd_vc0=f(c0["mean_vc_km_weighted"], 2), rd_vc1=f(cw["mean_vc_km_weighted"], 2),
        rd_maxvc0=f(c0["max_vc"], 2), rd_maxvc1=f(cw["max_vc"], 2),
        rd_over0=f(c0["km_over_threshold"], 1), rd_over1=f(cw["km_over_threshold"], 1),
        rd_speed0=f(c0["mean_speed_kmh_flow_weighted"], 0), rd_speed1=f(cw["mean_speed_kmh_flow_weighted"], 0),
        rd_growth=pct(rs["corridor_traffic_growth"], 0), rd_moved=i(rs["vehicle_km_moved_off_other_roads"]),
        rd_net_over0=f(n0["km_over_threshold"], 1), rd_net_over1=f(nw["km_over_threshold"], 1),
        rd_dvh=i(n0["vehicle_hours"] - nw["vehicle_hours"]),
        rd_dvh_pct=pct(1 - nw["vehicle_hours"] / n0["vehicle_hours"], 2),
        rd_dvkm=i(nw["vehicle_km"] - n0["vehicle_km"]), rd_dvkm_pct=pct(nw["vehicle_km"] / n0["vehicle_km"] - 1, 2),
        rd_down=i(rs["other_links_vc_down_by_0_05"]), rd_up=i(rs["other_links_vc_up_by_0_05"]),
        rd_ind=i(ind["car_trips_per_hour"]), rd_ind_pct=pct(ind["share_of_car_trips"], 2),
        rd_dt_min=f(-ind["mean_car_time_change_min"], 2),
        rd_car_vh=f(q["car_vehicle_hours_per_peak_hour"], 1), rd_car_s=f(q["car_mean_time_saving_s_per_trip"], 1),
        rd_faster=i(q["car_od_pairs_faster"]), rd_slower=i(q["car_od_pairs_slower"]),
        rd_fuel_km=f(q["fuel_cost_sgd_per_km"], 3),
        rd_annual=sm(b["total"], 2), rd_time=sm(b["car_user_time"], 2), rd_fuel=sm(b["car_user_fuel"], 2),
        rd_nonfuel=sm(b["car_non_fuel_operating"], 2), rd_co2=sm(b["co2"], 2),
        rd_pvb=sm(core["pvb_sgd"], 1), rd_pvc=sm(core["pvc_sgd"], 0), rd_npv=sm(core["npv_sgd"], 0),
        rd_bcr=f(core["bcr"], 2), rd_cap=sm(core["capital_sgd"], 0), rd_opex_pv=sm(core["pv_operating_sgd"], 0),
        rd_cap_cfg=i(rc["costs"]["capital_cost_pv_sgd_million"]["value"]),
        rd_opex_cfg=i(rc["costs"]["operating_cost_sgd_million_per_year"]["value"]),
        rd_breakeven=breakeven(r), rd_sw_mult=f(sw["benefit_multiple_for_bcr_1"], 1),
        rd_bcr_min=f(r["sensitivity"]["bcr_min"], 2), rd_bcr_max=f(r["sensitivity"]["bcr_max"], 2),
        rd_n_tests=i(r["sensitivity"]["tests"]), rd_n_tests_ge1=i(r["sensitivity"]["tests_with_bcr_at_least_1"]),
        rd_n_pa=i(d["planning_areas_with_commuters"]), rd_n_losing=i(d["planning_areas_losing"]),
        rd_top5_share=pct(d["top5_share"], 0), rd_unattributed=sm(d["not_attributed_sgd_per_year"], 2),
        rd_per=f(d["all_benefit_per_commuter_sgd"], 2), rd_top_region=top_region(r), ap_top_region=top_region(rail),
        rd_fuel_abs=sm(abs(b["car_user_fuel"]), 2))
    c["rd_component_table"] = _component_table(r)
    rank = pd.read_csv(RES / "road_scheme_corridor_ranking.csv")
    c["rd_runner_maxvc"] = f(rank.max_vc.iloc[1], 1)
    c["rd_rank_table"] = table(
        ["Road (OpenStreetMap name)", "class", "directed km", f"km above V/C {c['rd_thr']}", "highest V/C",
         "mean V/C (km-weighted)"],
        [[x.name, x.highway, f(x.directed_km, 1), f(x.km_over_threshold, 1), f(x.max_vc, 2), f(x.mean_vc_km_weighted, 2)]
         for x in rank.head(5).itertuples(index=False)])
    sens = pd.read_csv(RES / "road_scheme_appraisal_sensitivity.csv")
    c["rd_sens_table"] = table(
        ["Test", "annual benefit (S$ m)", "PVB (S$ m)", "PVC (S$ m, illustrative)", "NPV (S$ m)", "BCR (illustrative)"],
        [[x.test, f(x.annual_benefit_sgd_million, 2), f(x.pvb_sgd_million, 1), i(x.pvc_sgd_million), i(x.npv_sgd_million),
          f(x.bcr, 2)] for x in sens.itertuples()])
    pa = pd.read_csv(RES / "road_scheme_appraisal_benefits_by_planning_area.csv")
    c["rd_pa_table"] = table(
        ["Planning area of residence", "Region", "commuters 2030", "road user benefit (S$ m a year)", "share of benefit",
         "share of commuters", "S$ per commuter a year"],
        [[x.planning_area.title(), x.region.title().replace(" Region", ""), i(x.commuters_daily_2030),
          sm(x.user_benefit_sgd_per_year, 2), pct(x.share_of_user_benefit), pct(x.share_of_commuters),
          f(x.user_benefit_sgd_per_commuter_per_year, 2)] for x in pd.concat([pa.head(5), pa.tail(2)]).itertuples()])
    c["rd_region_table"] = table(
        ["Region of residence", "share of road user benefit", "S$ per commuter a year"],
        [[k.title().replace(" Region", ""), pct(x["share"]), f(x["per_commuter_sgd"], 2)]
         for k, x in sorted(d["by_region"].items(), key=lambda kv: -kv[1]["share"])])

    def col(x, what, demand, vkm):
        bb, cc, dd = x["annual_benefits_sgd"], x["core"], x["distribution"]
        return [what, demand, sm(bb["total"], 2), sm(bb["pt_user_time"], 2), sm(bb["car_user_time"], 2),
                sm(bb["car_user_fuel"] + bb["car_non_fuel_operating"], 2), sm(bb["co2"], 2), vkm,
                sm(cc["pvb_sgd"], 0), f"{sm(cc['pvc_sgd'], 0)} (ILLUSTRATIVE)", f"{f(cc['bcr'], 2)} (illustrative)",
                breakeven(x), top_region(x), f"{i(dd['planning_areas_losing'])} of {i(dd['planning_areas_with_commuters'])}"]

    rows = ["What changes", "Demand response in the model", "Benefit, S$ million a year", "of which public-transport user time",
            "of which road user time", "of which car operating costs (fuel and non-fuel)", "of which CO2",
            "Vehicle-km per peak hour", "Present value of benefits, S$ million", "Present value of costs, S$ million",
            "Benefit-cost ratio", "Capital cost at which benefits equal costs", "Region with the largest share of user benefit",
            "Planning areas whose residents lose"]
    rq = rail["quantities"]
    summ = json.loads((RES / "summary.json").read_text(encoding="utf-8"))["pt_network"]
    a_ = col(rail, f"{summ['stations_with_jrl'] - summ['stations_base']} new rail stations in the West Region",
             "mode choice (car trips fall); destinations fixed",
             f"{rq['vehicle_km_change_per_peak_hour']:+,.0f}")
    b_ = col(r, f"one more {rs['direction']} lane on {rs['directed_km']:.1f} km of the {rs['road_name']}",
             "none: fixed car matrix, routes only", f"{q['vehicle_km_change_per_peak_hour']:+,.0f}")
    c["compare_table"] = table(["", "Jurong Region Line (rail)", "Road scheme (ILLUSTRATIVE)"],
                               [[n_, x_, y_] for n_, x_, y_ in zip(rows, a_, b_)])
    c["rd_param_table"] = table(["Parameter (config/road_scheme.json)", "Value", "Status", "Note"], _label_rows(rc))
    return c


def _appraisal_context() -> dict:
    r = json.loads((RES / "appraisal.json").read_text(encoding="utf-8"))
    ac = json.loads((REPO / "config" / "appraisal.json").read_text(encoding="utf-8"))
    q, b, core, sw, d, lu = (r["quantities"], r["annual_benefits_sgd"], r["core"], r["switching"], r["distribution"],
                             r["land_use_test"])
    pvs = r["present_values_sgd"]
    val, ann, sch, cst = ac["values"], ac["annualisation"], ac["scheme"], ac["costs"]
    rates = ac["discounting"]["schedule"]["value"]
    gb = ac["discounting"]["schedule_green_book_2026"]["value"]
    c = dict(
        ap_pvb=sm(core["pvb_sgd"], 0), ap_pvc=sm(core["pvc_sgd"], 0), ap_cap=sm(core["capital_sgd"], 0),
        ap_opex_pv=sm(core["pv_operating_sgd"], 0), ap_npv=sm(core["npv_sgd"], 0), ap_bcr=f(core["bcr"], 2),
        ap_annual=sm(b["total"]), ap_pt_annual=sm(b["pt_user_time"]), ap_car_annual=sm(b["car_user_time"], 2),
        ap_nonfuel_annual=sm(b["car_non_fuel_operating"], 2), ap_co2_annual=sm(b["co2"], 2),
        ap_pt_share=pct(r["annual_shares"]["pt_user_time"]),
        ap_road_share=pct(1 - r["annual_shares"]["pt_user_time"]),
        ap_pt_hours=i(q["pt_person_hours_per_day_one_way"]), ap_pt_hours_existing=i(q["pt_person_hours_existing_users"]),
        ap_pt_existing_share=pct(q["pt_person_hours_existing_users"] / q["pt_person_hours_per_day_one_way"]),
        ap_pt_trips_dm=i(q["pt_trips_per_day_one_way_do_minimum"]), ap_pt_trips_ds=i(q["pt_trips_per_day_one_way_do_something"]),
        ap_pt_new=i(q["pt_trips_per_day_one_way_do_something"] - q["pt_trips_per_day_one_way_do_minimum"]),
        ap_pt_saving_min=f(q["pt_mean_saving_min_per_pt_trip"], 2), ap_logsum_hours=i(q["pt_person_hours_logsum"]),
        ap_logsum_ratio=f(q["rule_of_half_over_logsum"], 4), ap_car_vh=f(q["car_vehicle_hours_per_peak_hour"], 1),
        ap_car_s=f(q["car_mean_time_saving_s_per_trip"], 2), ap_dvkm=i(-q["vehicle_km_change_per_peak_hour"]),
        ap_dvh=i(q["vehicle_hours_do_minimum"] - q["vehicle_hours_do_something"]),
        ap_dq=i(q["car_trips_per_peak_hour_do_minimum"] - q["car_trips_per_peak_hour_do_something"]),
        ap_slower=i(q["car_od_pairs_slower"]), ap_faster=i(q["car_od_pairs_faster"]),
        ap_factor=f(core["pv_per_annual_unit"], 2), ap_first=str(core["first_benefit_year"]),
        ap_last=str(core["last_benefit_year"]), ap_years=i(sch["appraisal_years"]["value"]),
        ap_base_year=str(sch["base_year"]["value"]), ap_vot=f(val["value_of_time_sgd_per_hour"]["value"], 2),
        ap_vot_range=pct(val["value_of_time_range"]["value"], 0), ap_days=i(ann["working_days_per_year"]["value"]),
        ap_peak_hours=g(ann["road_peak_hours_per_day"]["value"]), ap_cap_cfg=i(cst["capital_cost_pv_sgd_million"]["value"]),
        ap_opex_cfg=i(cst["operating_cost_sgd_million_per_year"]["value"]),
        ap_nonfuel_cfg=f(val["non_fuel_cost_sgd_per_km"]["value"], 2),
        ap_co2_cfg=f(val["co2_kg_per_vehicle_km"]["value"] * 1000, 0), ap_carbon=i(val["carbon_price_sgd_per_tonne"]["value"]),
        ap_rate1=pct(rates[0][1]), ap_rate1_to=i(rates[0][0]), ap_rate2=pct(rates[1][1]),
        ap_gb_rate1=pct(gb[0][1], 2), ap_gb_rate2=pct(gb[1][1], 2),
        ap_high_rate=pct(ac["discounting"]["high_rate"]["value"], 0),
        ap_sw_mult=f(sw["benefit_multiple_for_bcr_1"], 2), ap_sw_cap=sm(sw["capital_cost_for_bcr_1_sgd"], 0),
        ap_sw_vot=f(sw["value_of_time_for_bcr_1_sgd_per_hour"], 2), ap_sw_annual=sm(sw["annual_benefit_for_bcr_1_sgd"], 0),
        ap_sw_vot_mult=f(sw["value_of_time_for_bcr_1_sgd_per_hour"] / val["value_of_time_sgd_per_hour"]["value"], 1),
        ap_bcr_min=f(r["sensitivity"]["bcr_min"], 2), ap_bcr_max=f(r["sensitivity"]["bcr_max"], 2),
        ap_n_tests=i(r["sensitivity"]["tests"]), ap_n_tests_ge1=i(r["sensitivity"]["tests_with_bcr_at_least_1"]),
        ap_west_share=pct(d["west_region_share"], 0), ap_west_comm_share=pct(d["west_region_share_of_commuters"], 0),
        ap_tengah_share=pct(d["tengah_share"]), ap_tengah_comm_share=pct(d["tengah_share_of_commuters"]),
        ap_tengah_per=i(d["tengah_benefit_per_commuter_sgd"]), ap_all_per=i(d["all_benefit_per_commuter_sgd"]),
        ap_top5_share=pct(d["top5_share"], 0), ap_n_pa=i(d["planning_areas_with_commuters"]),
        ap_n_losing=i(d["planning_areas_losing"]), ap_unattributed=sm(d["not_attributed_sgd_per_year"], 2),
        ap_lu_with=sm(lu["pt_user_time_sgd_per_year_with_tengah"]),
        ap_lu_without=sm(lu["pt_user_time_sgd_per_year_2020_land_use"]),
        ap_lu_diff=sm(lu["pt_user_time_sgd_per_year_with_tengah"] - lu["pt_user_time_sgd_per_year_2020_land_use"]),
        ap_lu_share=pct(lu["share_of_pt_user_benefit_due_to_tengah"]),
        ap_lu_pvb_with=sm(lu["pvb_pt_user_time_with_tengah_sgd"], 0),
        ap_lu_pvb_without=sm(lu["pvb_pt_user_time_2020_land_use_sgd"], 0),
        ap_lu_pvb_diff=sm(lu["pvb_pt_user_time_with_tengah_sgd"] - lu["pvb_pt_user_time_2020_land_use_sgd"], 0))
    c["ap_component_table"] = _component_table(r)
    sens = pd.read_csv(RES / "appraisal_sensitivity.csv")
    c["ap_sens_table"] = table(
        ["Test", "annual benefit (S$ m)", "PVB (S$ m)", "PVC (S$ m, illustrative)", "NPV (S$ m)", "BCR (illustrative)"],
        [[x.test, f(x.annual_benefit_sgd_million, 1), i(x.pvb_sgd_million), i(x.pvc_sgd_million), i(x.npv_sgd_million),
          f(x.bcr, 2)] for x in sens.itertuples()])
    pa = pd.read_csv(RES / "appraisal_benefits_by_planning_area.csv")
    c["ap_pa_table"] = table(
        ["Planning area of residence", "Region", "commuters 2030", "user benefit (S$ m a year)", "share of benefit",
         "share of commuters", "S$ per commuter a year"],
        [[x.planning_area.title(), x.region.title().replace(" Region", ""), i(x.commuters_daily_2030),
          sm(x.user_benefit_sgd_per_year, 2), pct(x.share_of_user_benefit), pct(x.share_of_commuters),
          i(x.user_benefit_sgd_per_commuter_per_year)] for x in pa.head(10).itertuples()])
    c["ap_region_table"] = table(
        ["Region of residence", "share of user benefit", "S$ per commuter a year"],
        [[k.title().replace(" Region", ""), pct(x["share"]), i(x["per_commuter_sgd"])]
         for k, x in sorted(d["by_region"].items(), key=lambda kv: -kv[1]["share"])])
    c["ap_param_table"] = table(["Parameter (config/appraisal.json)", "Value", "Status", "Note / source"], _label_rows(ac))
    return c


def _survey_context() -> dict:
    r = json.loads((RES / "survey.json").read_text(encoding="utf-8"))
    sc = json.loads((REPO / "config" / "survey.json").read_text(encoding="utf-8"))
    de, sf, rs = r["design"], r["saved_file"], r["repeated_sampling"]
    dc = sc["design"]
    h = rs["headline"]
    labels = {"car_share": "Car share of commuters", "pt_share": "Public-transport share of commuters",
              "trip_rate": "Commuting trips per resident per weekday"}

    def val(meas, x):
        return f(x, 3) if meas == "trip_rate" else pct(x)

    def dev(meas, x):
        return f"{x:+.3f}" if meas == "trip_rate" else f"{pp(x)} pts"

    c = dict(
        sv_completed=i(de["completed_households"]), sv_issued=i(de["issued_households"]),
        sv_rr_expected=pct(de["expected_response_rate"], 0), sv_margin_target=f(dc["target_margin_mode_share"]["value"] * 100, 1),
        sv_trip_target=pct(dc["target_relative_margin_trip_rate"]["value"], 0), sv_binding=" and ".join(de["binding_targets"]),
        sv_completed_min=i(de["completed_min"]), sv_completed_max=i(de["completed_max"]),
        sv_frac_min=pct(de["sampling_fraction_min"], 2), sv_frac_max=pct(de["sampling_fraction_max"], 2),
        sv_prop_worst=f(de["worst_margin_if_proportional"] * 100, 2),
        sv_prop_region=de["worst_margin_region_if_proportional"].title().replace(" Region", ""),
        sv_zones_under1=i(de["zones_expecting_under_one_household"]), sv_zones_res=i(de["zones_with_residents"]),
        sv_zones_saved=i(de["zones_in_saved_file"]), sv_resp_hh=i(sf["responding_households"]),
        sv_rr_saved=pct(sf["response_rate"]), sv_persons=i(sf["persons"]), sv_commuters=i(sf["commuters"]),
        sv_rake_it=i(sf["raking_iterations"]), sv_deff_design=f(sf["kish_deff_design_weights"], 3),
        sv_deff_raked=f(sf["kish_deff_raked_weights"], 3), sv_wmin=i(sf["raked_weight_min"]), sv_wmax=i(sf["raked_weight_max"]),
        sv_priv_unw=pct(sf["unweighted_private_share"]), sv_priv_cen=pct(sf["census_private_share"]),
        sv_age_unw=pct(sf["unweighted_working_age_share"]), sv_age_cen=pct(sf["census_working_age_share"]),
        sv_inside=i(sf["intervals_containing_truth_raked"]), sv_intervals=i(sf["intervals_raked"]),
        sv_R=i(rs["replicates"]), sv_rr_mean=pct(rs["mean_response_rate"]), sv_cells=i(rs["cells"]),
        sv_cells_better=i(rs["cells_raked_rmse_below_unweighted"]), sv_cells_better_design=i(rs["cells_raked_rmse_below_design"]),
        sv_worse_list=("none" if not rs["cells_raked_rmse_not_below_unweighted"]
                       else "; ".join(rs["cells_raked_rmse_not_below_unweighted"])),
        sv_car_truth=pct(h["car_share"]["truth"]), sv_car_bias_unw=pp(h["car_share"]["bias_unweighted"]),
        sv_car_bias_raked=pp(h["car_share"]["bias_raked"]), sv_car_removed=pct(h["car_share"]["bias_removed_by_raking"], 0),
        sv_pt_removed=pct(h["pt_share"]["bias_removed_by_raking"], 0),
        sv_trip_removed=pct(h["trip_rate"]["bias_removed_by_raking"], 0),
        sv_car_cov=pct(h["car_share"]["coverage_raked"], 0), sv_trip_cov=pct(h["trip_rate"]["coverage_raked"], 0),
        sv_cov_min=pct(rs["raked_coverage_min"], 0), sv_cov_max=pct(rs["raked_coverage_max"], 0),
        sv_regions_meeting=i(rs["regions_meeting_mode_share_margin"]),
        sv_margin_lo=f(min(rs["achieved_margin_car_share_by_region_raked"].values()) * 100, 1),
        sv_margin_hi=f(max(rs["achieved_margin_car_share_by_region_raked"].values()) * 100, 1),
        sv_seed=str(sf["seed"]), sv_rho=g(dc["intra_household_correlation"]["value"]),
        sv_pph=g(dc["persons_per_household"]["value"]),
        sv_car_effect=g(sc["synthetic"]["response_per_car_commuter"]["value"]))
    size = pd.read_csv(RES / "survey_sample_size.csv")
    c["sv_size_table"] = table(
        ["Region", "residents", "Census car share", "design effect (mode share)", "households for mode share",
         "design effect (trip rate)", "households for trip rate", "completed households", "issued households",
         "sampling fraction", "mode-share margin if the total were allocated in proportion (points)"],
        [[x.region.title().replace(" Region", ""), i(x.residents), pct(x.census_car_share), f(x.deff_mode_share, 2),
          i(x.households_for_mode_share), f(x.deff_trip_rate, 2), i(x.households_for_trip_rate), i(x.completed_households),
          i(x.issued_households), pct(x.sampling_fraction, 2), f(x.margin_mode_share_if_proportional * 100, 2)]
         for x in size.itertuples()]
        + [["**Total**", i(size.residents.sum()), "", "", "", "", "", f"**{i(size.completed_households.sum())}**",
            f"**{i(size.issued_households.sum())}**", "", ""]])
    e = sf["estimates_all"]
    c["sv_est_table"] = table(
        ["Whole island, saved file", "truth", "unweighted", "design weights", "raked weights (95% interval)"],
        [[labels[m], val(m, h[m]["truth"]), val(m, e[m]["unweighted"]["estimate"]), val(m, e[m]["design"]["estimate"]),
          f"{val(m, e[m]['raked']['estimate'])} ({val(m, e[m]['raked']['lower'])} to {val(m, e[m]['raked']['upper'])})"]
         for m in labels])
    c["sv_acc_table"] = table(
        ["Whole island, " + c["sv_R"] + " synthetic surveys", "truth", "bias: unweighted", "bias: design weights",
         "bias: raked", "bias removed by raking", "RMSE: unweighted", "RMSE: raked", "95% interval coverage: raked"],
        [[labels[m], val(m, h[m]["truth"]), dev(m, h[m]["bias_unweighted"]), dev(m, h[m]["bias_design"]),
          dev(m, h[m]["bias_raked"]), pct(h[m]["bias_removed_by_raking"], 0),
          f(h[m]["rmse_unweighted"], 4), f(h[m]["rmse_raked"], 4), pct(h[m]["coverage_raked"], 0)] for m in labels])
    tr = rs["achieved_relative_margin_trip_rate_by_region_raked"]
    c["sv_margin_table"] = table(
        ["Region", "raked bias of the car share (points)", "car share: mean half-width of the 95% interval (points)",
         "target (points)", "trip rate: mean half-width as a share of the truth", "target"],
        [[k.title().replace(" Region", ""), pp(rs["regions_car_share_bias_raked"][k], 1),
          f(x * 100, 2), c["sv_margin_target"], pct(tr[k]), c["sv_trip_target"]]
         for k, x in rs["achieved_margin_car_share_by_region_raked"].items()])
    c["sv_trip_regions_meeting"] = i(rs["regions_meeting_trip_rate_margin"])
    c["sv_trip_margin_lo"] = pct(min(tr.values()))
    c["sv_trip_margin_hi"] = pct(max(tr.values()))
    c["sv_car_bias_unw_abs"] = f(abs(h["car_share"]["bias_unweighted"]) * 100, 1)
    c["sv_param_table"] = table(["Parameter (config/survey.json)", "Value", "Status", "Note"], _label_rows(sc))
    return c


def fill(template: str, ctx: dict) -> str:
    missing = sorted(set(re.findall(r"{{(\w+)}}", template)) - set(ctx))
    if missing:
        raise KeyError(f"placeholders without a value: {missing}")
    return re.sub(r"{{(\w+)}}", lambda m: ctx[m.group(1)], template)


def render_all() -> dict:
    ctx = context()
    return {dst: fill((DOCS / src).read_text(encoding="utf-8"), ctx) for src, dst in TARGETS.items()}


def write_all() -> None:
    for dst, text in render_all().items():
        dst.write_text(text, encoding="utf-8", newline="\n")
