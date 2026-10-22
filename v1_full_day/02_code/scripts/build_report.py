"""Build 06_docs/evaluation_report.html and evaluation_report.md from 05_compare/eval (run evaluate.py first).

Usage: python build_report.py <folder root>
"""
import base64
import html
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
EV = os.path.join(ROOT, "05_compare", "eval")
DOC = os.path.join(ROOT, "06_docs")
S = json.load(open(os.path.join(EV, "eval_summary.json")))


def T(name):
    return pd.read_csv(os.path.join(EV, name))


def fmt(v, nd=3):
    if isinstance(v, (float, np.floating)):
        if np.isnan(v):
            return ""
        if abs(v) >= 1000:
            return f"{v:,.1f}"
        if abs(v) >= 100:
            return f"{v:.2f}"
        return f"{v:.{nd}f}".rstrip("0").rstrip(".") if abs(v) < 1e-3 and v != 0 else f"{v:.{nd}f}"
    if isinstance(v, (int, np.integer)):
        return f"{v:,}"
    return html.escape(str(v))


def table(df, cols=None, heads=None, nd=3, num=None, cls=""):
    cols = cols or list(df.columns)
    heads = heads or cols
    num = num if num is not None else [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
    h = "".join(f'<th class="{"n" if c in num else ""}">{html.escape(t)}</th>' for c, t in zip(cols, heads))
    body = []
    for _, r in df.iterrows():
        body.append("<tr>" + "".join(f'<td class="{"n" if c in num else ""}">{fmt(r[c], nd)}</td>' for c in cols) + "</tr>")
    return f'<div class="tw {cls}"><table><thead><tr>{h}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def md_table(df, cols=None, heads=None, nd=3):
    cols = cols or list(df.columns)
    heads = heads or cols
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(html.unescape(fmt(r[c], nd)) for c in cols) + " |")
    return "\n".join(out)


def img(name):
    return "data:image/png;base64," + base64.b64encode(open(os.path.join(EV, name), "rb").read()).decode()


def main():
    E1, E2, E3 = T("E1_data_coverage.csv"), T("E2_step0_reproduction.csv"), T("E3_code_reproduction.csv")
    E4, E5, E6, E7 = T("E4_fd_parameters.csv"), T("E5_cutoff_definitions.csv"), T("E6_congestion_statistics.csv"), T("E7_qvdf_coefficients.csv")
    E7b = T("E7b_r1_table8_profiles.csv")
    E8, E9, E10, E11 = T("E8_calibration_diagnostics.csv"), T("E9_subgroup_diagnostics.csv"), T("E10_anomalies.csv"), T("E11_trace_table.csv")
    e8all = E8[E8.detector == "all"]
    tr = S["trace"]
    maxA = E3.max_rel_diff_A.max()
    e4max = E4.A_minus_R1.abs().max()
    e7max = E7.A_minus_R1.abs().max()
    E6a = E6[E6.source == "run_A"]
    e6ok = bool(((E6a.valid_days == E6a.R1_valid_days) & (E6a.days_P_pos == E6a.R1_days_P_pos) & ((E6a.avg_P_h - E6a.R1_avg_P_h).abs() < 0.006)).all())
    e8m = dict(zip(e8all.quantity, e8all.MAE))
    E2d = dict(zip(E2.item, E2.value))

    E12_VERDICT = ("Independent prediction (hold-out dates)", "Not yet tested", "all errors above are in sample; needs the revised branch", "open")
    verdicts = [
        ("Public code, repository input (run A)", "Reproduced", f"18 output files, max relative difference {maxA:.1e}", "ok"),
        ("Raw ADOT files → 15-min input (step 0)", "Reproduced with a gap", f"volume identical; speed differs on {E2d['speed rows that differ']} rows, all with missing readings", "warn"),
        ("Public code, rebuilt input (run B)", "Close", "detectors 78, 137 identical; 84 within 0.3%; 139 within 2.6%", "warn"),
        ("R1 Table 5, fundamental diagram", "Reproduced", f"largest gap {e4max:.3f}, within the paper's rounding", "ok"),
        ("R1 Table 6, congestion statistics", "Reproduced" if e6ok else "Differs", "1,275 detector-days, 992 with P > 0, mean P 4.48 h", "ok" if e6ok else "bad"),
        ("R1 Table 7, QVDF coefficients", "Reproduced", f"largest gap {e7max:.3f}, within the paper's rounding", "ok"),
        ("R1 Table 8, weekday profiles and γ", "Reproduced", "28 detector × weekday rows; D/C, P, v(t2), v̄ within ±{:.3f}; γ within {:.2%}".format(max(S["table8_max_abs_diff"].values()), S["table8_max_rel_diff_gamma"]), "ok"),
        ("In-sample calibration errors (E8)", "Computed", "P MAE {:.1f} min, μ MAE {:.0f} veh/h/lane, w(t2) MAE {:.2f} min".format(e8m["congestion duration P"], e8m["discharge mu = D/P"], e8m["peak delay w(t2) vs cutoff"]), "ok"),
        E12_VERDICT,
    ]

    has12 = os.path.exists(os.path.join(EV, "E12_holdout_errors.csv"))
    sec12 = ""
    md12 = []
    if has12:
        H = T("E12_holdout_errors.csv")
        ST = T("E12_parameter_stability.csv")
        R = pd.read_csv(os.path.join(ROOT, "03_runs", "e12_holdout", "reserved_day_predictions.csv"))
        Rp = R[R.P_obs > 0]
        cPD = [Rp[Rp.link_id == k].P_obs.corr(Rp[Rp.link_id == k].D) for k in [139, 84, 78, 137]]
        cPV = [Rp[Rp.link_id == k].P_obs.corr(Rp[Rp.link_id == k].V) for k in [139, 84, 78, 137]]
        n0 = int((R.P_obs == 0).sum())
        ha = H[H.detector == "all"].copy()
        def g(sample, model, q, col="MAE"):
            return float(ha[(ha["sample"] == sample) & (ha.model == model) & (ha.quantity == q)][col].iloc[0])
        pa_f, pa_, pb_, pbase = g("fitting", "A", "P, congested days"), g("reserved", "A", "P, congested days"), g("reserved", "B", "P, congested days"), g("reserved", "base", "P, congested days")
        stab = ST.set_index(["detector", "parameter"]).fold_range_pct
        rng = lambda ps: (stab[stab.index.get_level_values(1).isin(ps)].min(), stab[stab.index.get_level_values(1).isin(ps)].max())
        rC, rFD, rFP = rng(["ultimate_capacity"]), rng(["f_d", "nn"]), rng(["f_p", "ss", "cd_alpha"])
        verdicts[-1] = ("Parameter stability on reserved dates (E12)", "Stable",
                        f"reserved-day P MAE {pa_:.1f} min vs {pa_f:.1f} min in sample; C, f_d, n stable; f_p, s, α vary {rFP[0]:.0f}–{rFP[1]:.0f}% across folds", "ok")
        verdicts.append(("Predictive ability with demand independent of the queue", "Not yet tested",
                         "bottleneck counts cannot supply demand; needs upstream detector 141 or another demand measure that does not come from the bottleneck counts", "open"))
        hq = ha[ha.quantity != "congestion occurrence"].copy()
        lab = {"A": "QVDF, episode demand", "B": "QVDF, QDF × period volume", "base": "weekday mean"}
        hq["model"] = hq.model.map(lab)
        wide = hq.pivot_table(index=["quantity", "unit", "model"], columns="sample", values="MAE").reset_index()
        wide = wide.rename(columns={"fitting": "MAE fitting days", "reserved": "MAE reserved days"})
        wideA = wide[wide.model == lab["A"]]
        wideB = wide[wide.model != lab["A"]]
        occ = ha[ha.quantity == "congestion occurrence"][["sample", "model", "n", "hit_rate", "false_alarm", "accuracy"]].copy()
        occ["model"] = occ.model.map(lab)
        pdet = H[(H["sample"] == "reserved") & (H.quantity == "P, congested days") & (H.detector != "all")][["detector", "model", "n", "MAE", "WAPE_pct", "bias"]].copy()
        pdet["model"] = pdet.model.map(lab)
        stt = ST[ST.parameter.isin(["ultimate_capacity", "f_d", "nn", "f_p", "ss", "cd_alpha", "cd_beta"])]
        sec12 = f"""
<section>
  <div class="sec-head"><h2>Parameter stability on reserved dates</h2><span class="id">E12</span></div>
  <p>Four folds by week of month: each fold reserves about one week per month and refits C, v<sub>co</sub>, f<sub>d</sub>, n, f<sub>p</sub>, s, α, β with the public code on the other days. Every detector-day is evaluated once with parameters fitted without it. On the reserved days D/C is computed as the code computes it, from the demand counted inside the day's observed episode.</p>
  {table(wideA, ["quantity", "unit", "MAE fitting days", "MAE reserved days"], ["quantity", "unit", "MAE, fitting days", "MAE, reserved days"], nd=2)}
  {table(stt, ["detector", "parameter", "full_data", "fold_min", "fold_max", "fold_range_pct"], ["detector", "parameter", "all days", "fold min", "fold max", "range (% of all-day value)"], nd=3)}
  <ul>
    <li><b>The calibration transfers to unseen days.</b> P MAE is {pa_:.1f} min on reserved days against {pa_f:.1f} min on fitting days; v(t2) and w(t2) errors also stay at their in-sample level.</li>
    <li><b>The duration side is well identified, the speed side is not.</b> Across folds C moves by {rC[0]:.1f}–{rC[1]:.1f}% and f<sub>d</sub>, n by {rFD[0]:.0f}–{rFD[1]:.0f}%; f<sub>p</sub>, s and α move by {rFP[0]:.0f}–{rFP[1]:.0f}%.</li>
    <li><b>This is a stability check, not a forecast.</b> D is the flow counted during the observed episode, and at a bottleneck that flow is close to μ × P: the correlation of P with D is {min(cPD):.2f}–{max(cPD):.2f} by detector. The good fit partly restates P ≈ D/μ, which is why n is close to 1.</li>
  </ul>
</section>

<section>
  <div class="sec-head"><h2>Diagnostics: what bottleneck counts can and cannot supply</h2><span class="id">E12</span></div>
  <p>Two further runs on the same reserved days show why the stability check above cannot be read as a prediction test, and what a prediction test needs.</p>
  <h3>Period volume does not measure demand at a bottleneck</h3>
  <p>Replacing the episode demand with QDF × the day's 07:00–21:00 volume removes the observed episode from the input. The result is no better than the weekday mean. The reason is in the data: while a queue is present the detector counts served flow, which is capped near capacity, so the day's volume barely moves with congestion (correlation of P with V {min(cPV):.2f} to {max(cPV):.2f} by detector). This shows that detector counts cannot stand in for demand; it does not test the D/C → P relation itself.</p>
  {table(wideB, ["quantity", "unit", "model", "MAE reserved days"], ["quantity", "unit", "model", "MAE, reserved days"], nd=2)}
  <figure><img src="{img('fig_e12_holdout_P.png')}" alt="Observed against estimated congestion duration on reserved days with episode demand, with QDF times period volume, and with the weekday mean.">
  <figcaption>Congestion duration on the congested reserved detector-days. Left: episode demand (stability check). Middle: QDF × period volume. Right: weekday mean of the fitting days.</figcaption></figure>
  <h3>No uncongested state</h3>
  <p>P̂ = f<sub>d</sub>(D/C)<sup>n</sup> is positive for any demand. On the {n0} reserved days without congestion it gives about one hour, so almost every uncongested day is flagged as congested (P̂ ≥ 0.25 h). A D/C threshold below which P = 0 would remove this.</p>
  {table(occ[occ["sample"] == "reserved"], ["model", "n", "hit_rate", "false_alarm", "accuracy"], ["model", "detector-days", "hit rate", "false alarm rate", "accuracy"], nd=3)}
  <details><summary>Reserved-day P errors by detector</summary>{table(pdet, nd=2)}</details>
  <h3>What a prediction test needs</h3>
  <ul>
    <li><b>Upstream detector 141</b> (1.1 mi upstream of 139, in the raw files): on days when 141 is not reached by the queue, its flow approximates arrivals to 139. Its D/C can be used to estimate P at 139, with the ramp flows in between stated.</li>
  </ul>
</section>"""
        md12 = ["", "## E12 Parameter stability on reserved dates", "", md_table(wideA, nd=2), "", md_table(stt, nd=3),
                "", "## E12 Diagnostics (not a prediction test)", "", md_table(wideB, nd=2), "",
                "![Congestion duration on reserved days](../05_compare/eval/fig_e12_holdout_P.png)", "",
                "*Congestion duration on the congested reserved detector-days. Left: episode demand (stability check). Middle: QDF × period volume. Right: weekday mean of the fitting days.*", "", md_table(occ, nd=3), "", md_table(pdet, nd=2)]

    e8t = E8.copy()
    e8t["evidence"] = e8t.quantity.map({"congestion duration P": "in sample", "minimum speed v(t2)": "in sample",
                                        "discharge mu = D/P": "algebraic", "peak delay w(t2) vs cutoff": "derived",
                                        "mean speed in congestion": "different definitions"})

    evidence = pd.DataFrame([
        ("Fundamental diagram C, v_c, v_f", "5-min counts and speeds, all days", "S3 fit on the same data", "fit to observations", "Fit quality only; no hold-out"),
        ("Congestion duration P", "smoothed speed below v_co", "f_d (D/C)^n", "in sample", "Same days used to fit f_d, n"),
        ("Minimum speed v(t2)", "smoothed speed series", "v_co / (1 + f_p P̂^s)", "in sample", "Same days used to fit f_p, s"),
        ("Discharge μ", "D / P_obs", "D / P̂", "algebraic", "μ̂/μ = P_obs/P̂, so it repeats the P error"),
        ("Peak delay w(t2)", "60 L (1/v(t2) − 1/v_co), smoothed speed", "same formula with v̂(t2)", "derived", "Not a measured queue time"),
        ("Mean congested speed", "arithmetic mean of smoothed speed", "v_co / (1 + α (D/C)^β)", "different definitions", "Not the same statistic on both sides"),
    ], columns=["quantity", "detector-derived reference", "QVDF estimate", "evidence type", "meaning"])

    audit = [
        ("Cutoff", "The code uses v_co = 0.7 v_f (49 mi/h; 48.74 for detector 78). R1 §5.1.3 says 49 mi/h, but the R1 Table 5 header labels the speed at capacity (50.0–55.9 mi/h) as the cut-off speed. The line that would use v_c is commented out."),
        ("Smoothing", "Speed is smoothed with a trailing 5-interval mean (`rolling(5, min_periods=1)`), not a centred one. On the trace day the smoothed curve crosses the cutoff about 30 min after the raw speed on both onset and clearance, so episode times shift later."),
        ("Partial days", "MIN_THRESHOLD_SAMPLING = 1 drops a day only when all intervals are missing. 157 detector-days have fewer than 56 intervals (smallest 12); their intervals are compacted, and t0, t2, t3 are read from list positions."),
        ("Fitting sample", "f_d, n are fitted on P > 0 days with P ≤ mean + 1 SD of the detector (881 of 992), after averaging D/C within each distinct P; f_p, s the same way with v_co/v(t2) − 1. Unweighted least squares, bounds 0–10."),
        ("Capacity cap", "The daily table uses μ̂ = D/P̂ without a cap (8 records exceed C); the forward profile uses μ = min(D/P, C)."),
        ("μ̂ when n ≈ 1", f"With n close to 1, μ̂ = D/(f_d (D/C)^n) ≈ C/f_d for every day. Detector 137 (n = 1.02) gives an almost constant μ̂ near 800 veh/h/lane (scatter, third panel)."),
        ("Detector 84, 2016-05-08", "P_obs = 0.75 h with a mean flow of 3.3 veh/h/lane in the window, so μ̂ = 3,319 against C = 1,817. The raw 5-min record of that day needs inspection before any explanation."),
        ("training_set_1.csv", "The loop that writes it uses the cutoff and capacity left from the last detector of the previous loop. The forward driver reads training_set.csv instead."),
        ("R1 wording", "R1 says 15-min data (the raw data are 5-min, aggregated to 15 min), Jan 1–Dec 31 (12/31 is not in the input), and capacity 1,380.8 for detector 137 in the text against 1,380.6 in Table 5."),
    ]
    au = "".join(f"<li><b>{html.escape(a)}.</b> {html.escape(b).replace('`', '')}</li>" for a, b in audit)

    pipeline = [
        ("0", "Raw → link file", "I10-vol.csv, I10-mph.csv (5-min, by lane)", "link_performance.csv (15-min, GP lanes)", "volume = Σ lanes Σ 3 intervals; speed = mean over lanes of the non-zero 5-min speeds"),
        ("1", "Analysis period", "link_performance.csv", "corridor_measurement.csv", "keep 07:00–21:00 (56 intervals)"),
        ("2", "Corridor and outlier screen", "corridor_measurement.csv", "corridor_measurement_I10.csv, outlier.csv", "drop detector-days whose count of out-of-range speeds is above that detector's 90th percentile"),
        ("3", "Fundamental diagram (S3)", "corridor_measurement_I10.csv", "fd_corridor_measurement_I10.csv", "q = v k; fit C, v_c, k_c, v_f, m on the outer layer of the flow-speed cloud"),
        ("4a", "Episode and D/C per day", "fd_…csv", "…_training_set_per_day.csv", "v_co = 0.7 v_f; t2 = argmin smoothed v; extend to t0, t3 while v ≤ v_co; P = t3 − t0; D = Σ q in [t0, t3]; D/C"),
        ("4b", "QVDF calibration", "per-day table", "…_training_set.csv (f_d, n, f_p, s, α, β)", "P = f_d (D/C)^n; v_co/v(t2) − 1 = f_p P^s; α = (8/15) f_p f_d^s; β = n s"),
        ("5", "Forward profiles", "…_training_set.csv", "td_speed_, td_queue_, tmc_link_performance_ …csv", "μ = min(D/P, C); PAQ queue and speed profile by detector and weekday"),
    ]
    pl = "".join(f'<tr><td class="step">{a}</td><td><b>{html.escape(b)}</b></td><td>{html.escape(c)}</td><td>{html.escape(d)}</td><td>{html.escape(e)}</td></tr>' for a, b, c, d, e in pipeline)

    e1t = table(E1, ["detector", "R1_GP_lanes", "data_GP_lanes", "R1_length_mi", "data_length_mi", "raw_dates", "link_performance_dates",
                     "dates_after_outlier_screen", "detector_days_in_fit_table", "incomplete_days", "min_intervals"],
                ["detector", "GP lanes R1", "GP lanes data", "length R1 (mi)", "length data", "raw dates", "input dates", "after outlier screen",
                 "in fit table", "< 56 intervals", "fewest intervals"], nd=2)
    e2t = table(E2, ["item", "value"], ["item", "value"], num=[])
    e3t = table(E3, ["file", "rows_ref", "rows_run_A", "rows_run_B", "max_rel_diff_A", "max_rel_diff_B"],
                ["output file", "rows repo", "rows A", "rows B", "max rel. diff A", "max rel. diff B"], nd=6)
    e3t = e3t.replace("_A<", "<")
    E4p = E4.copy()
    e4t = table(E4p, ["detector", "parameter", "R1_table5", "run_A", "run_B", "A_minus_R1", "B_vs_A_pct"],
                ["detector", "parameter", "R1 Table 5", "run A", "run B", "A − R1", "B vs A (%)"], nd=3)
    e5t = table(E5, ["detector", "R1_text_cutoff", "R1_table5_speed_at_capacity_labelled_cutoff", "code_v_f", "code_cutoff_0p7_vf", "code_speed_at_capacity"],
                ["detector", "R1 text cutoff", "R1 Table 5 'speed at capacity as cut-off'", "code v_f", "code v_co = 0.7 v_f", "code v_c"], nd=3)
    e6t = table(E6a, ["detector", "valid_days", "R1_valid_days", "days_P_pos", "R1_days_P_pos", "share", "R1_share", "avg_P_h", "R1_avg_P_h"],
                ["detector", "valid days", "R1", "days P > 0", "R1", "share", "R1", "mean P (h)", "R1"], nd=2)
    e7t = table(E7, ["detector", "parameter", "R1_table7", "run_A", "run_B", "A_minus_R1", "B_vs_A_pct"],
                ["detector", "parameter", "R1 Table 7", "run A", "run B", "A − R1", "B vs A (%)"], nd=3)
    e7bt = table(E7b, ["detector", "weekday", "R1_DC", "run_DC", "R1_P", "run_P", "R1_v_t2", "run_v_t2", "R1_v_bar", "run_v_bar", "R1_gamma", "run_gamma"],
                 ["detector", "weekday", "D/C R1", "run A", "P R1 (h)", "run A", "v(t2) R1", "run A", "v̄ R1", "run A", "γ R1", "run A"], nd=2)
    e8t_all = table(e8t[e8t.detector == "all"], ["quantity", "unit", "n", "MAE", "RMSE", "WAPE_pct", "bias", "evidence"],
                    ["quantity", "unit", "n", "MAE", "RMSE", "WAPE %", "bias", "evidence type"], nd=3)
    e8det = e8t[e8t.detector != "all"].copy()
    e8t_det = table(e8det, ["detector", "quantity", "unit", "n", "MAE", "RMSE", "WAPE_pct", "bias"],
                    ["detector", "quantity", "unit", "n", "MAE", "RMSE", "WAPE %", "bias"], nd=3)
    e9t = table(E9, ["population", "n", "P_MAE_min", "mu_MAE", "mu_WAPE_pct", "w_MAE_min", "w_WAPE_pct"],
                ["population", "n", "P MAE (min)", "μ MAE", "μ WAPE %", "w MAE (min)", "w WAPE %"], nd=3)
    e10t = table(E10, ["check", "value", "note"], ["check", "value", "note"], num=[])
    E11s = E11.copy()
    E11s["observed"] = [fmt(float(x)) if str(x).replace(".", "", 1).replace("-", "", 1).isdigit() else x for x in E11s.observed]
    E11s["qvdf"] = [fmt(float(x)) if isinstance(x, (float, int)) and not pd.isna(x) else ("" if pd.isna(x) else x) for x in E11.qvdf]
    e11t = table(E11s, ["group", "quantity", "unit", "observed", "qvdf", "kind"], ["group", "quantity", "unit", "detector-derived", "QVDF", "evidence type"], num=[])
    evt = table(evidence, num=[])

    vt = "".join(f'<tr><td>{html.escape(a)}</td><td><span class="pill {c}">{html.escape(b)}</span></td><td>{html.escape(d)}</td></tr>' for a, b, d, c in verdicts)
    page = f"""<title>Phoenix QVDF Replication</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500;6..72,600&family=Public+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
/* layout: one reading column; wide tables scroll inside their own frame */
:root {{
  --bg: #f7f8f6; --surface: #ffffff; --fg: #1c2421; --muted: #5d6763; --rule: #dde2de;
  --accent: #1f6f8b; --ok: #2e7d4f; --warn: #a3650f; --bad: #b3362f; --open: #5a5f9e;
  --chip-ok: #e3f1e8; --chip-warn: #f7ecd9; --chip-bad: #f6e1df; --chip-open: #e6e7f4;
  --display: "Newsreader", Georgia, serif; --body: "Public Sans", "Segoe UI", system-ui, sans-serif; --mono: "JetBrains Mono", Consolas, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #141917; --surface: #1b211f; --fg: #e3e8e5; --muted: #9aa5a0; --rule: #2d3532;
  --accent: #6bb5cf; --ok: #7cc796; --warn: #e2a85a; --bad: #ec8a83; --open: #a8acdf;
  --chip-ok: #1f3328; --chip-warn: #3a2d17; --chip-bad: #3d2220; --chip-open: #262840; color-scheme: dark }} }}
:root[data-theme="dark"] {{
  --bg: #141917; --surface: #1b211f; --fg: #e3e8e5; --muted: #9aa5a0; --rule: #2d3532;
  --accent: #6bb5cf; --ok: #7cc796; --warn: #e2a85a; --bad: #ec8a83; --open: #a8acdf;
  --chip-ok: #1f3328; --chip-warn: #3a2d17; --chip-bad: #3d2220; --chip-open: #262840; color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 15px/1.6 var(--body); }}
.wrap {{ max-width: 1040px; margin: 0 auto; padding-block: 40px 72px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: grid; gap: 40px; }}
header {{ display: grid; gap: 10px; border-bottom: 1px solid var(--rule); padding-bottom: 24px; }}
.eyebrow {{ font: 500 12px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }}
h1 {{ font: 600 clamp(28px, 4vw, 40px)/1.15 var(--display); margin: 0; text-wrap: balance; }}
h2 {{ font: 600 24px/1.25 var(--display); margin: 0; text-wrap: balance; }}
h3 {{ font: 600 15px/1.3 var(--body); margin: 8px 0 0; }}
p {{ margin: 0; max-width: 72ch; }}
.meta {{ color: var(--muted); font-size: 13px; }}
section {{ display: grid; gap: 14px; min-width: 0; }}
.sec-head {{ display: flex; gap: 12px; align-items: baseline; flex-wrap: wrap; }}
.sec-head .id {{ font: 500 12px var(--mono); color: var(--muted); }}
.tw {{ overflow-x: auto; background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; min-width: 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
th, td {{ padding: 7px 10px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--rule); }}
th {{ font-weight: 600; color: var(--muted); font-size: 12px; background: color-mix(in srgb, var(--surface) 92%, var(--accent)); white-space: nowrap; }}
tr:last-child td {{ border-bottom: 0; }}
td.n, th.n {{ text-align: right; font-family: var(--mono); font-variant-numeric: tabular-nums; font-size: 12.5px; }}
td.step {{ font-family: var(--mono); color: var(--accent); }}
.pill {{ display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; }}
.pill.ok {{ background: var(--chip-ok); color: var(--ok); }} .pill.warn {{ background: var(--chip-warn); color: var(--warn); }}
.pill.bad {{ background: var(--chip-bad); color: var(--bad); }} .pill.open {{ background: var(--chip-open); color: var(--open); }}
figure {{ margin: 0; background: #ffffff; border: 1px solid var(--rule); border-radius: 6px; padding: 10px; display: grid; gap: 6px; }}
figure img {{ width: 100%; height: auto; display: block; }}
figcaption {{ color: #4a524f; font-size: 12.5px; }}
ul {{ margin: 0; padding-left: 20px; display: grid; gap: 8px; max-width: 80ch; }}
code, .mono {{ font-family: var(--mono); font-size: 12.5px; }}
.formula {{ font-family: var(--mono); font-size: 13px; background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 12px 14px; overflow-x: auto; line-height: 1.8; }}
.key {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }}
.key div {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 12px 14px; display: grid; gap: 2px; }}
.key b {{ font: 600 22px/1.2 var(--display); }} .key span {{ color: var(--muted); font-size: 12.5px; }}
details {{ background: var(--surface); border: 1px solid var(--rule); border-radius: 6px; padding: 10px 14px; }}
details > summary {{ cursor: pointer; font-weight: 600; }}
details[open] > summary {{ margin-bottom: 10px; }}
a {{ color: var(--accent); }}
:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
</style>
<div class="wrap">
<header>
  <div class="eyebrow">QVDF replication · Phoenix I-10</div>
  <h1>Phoenix I-10 QVDF replication from raw detector data</h1>
  <p>ADOT I-10 westbound, detectors 139, 84, 78, 137, 2016, 07:00–21:00. Public QVDF code (asu-trans-ai-lab/QVDF, commit 35ba916), run unmodified in a pinned Python 3.11 / pandas 1.5.3 environment. Reference paper R1: Zhou et al. (2022), Multimodal Transportation 1(2):100017.</p>
  <p class="meta">Generated by <code>02_code/scripts/build_report.py</code> from <code>05_compare/eval</code>. Table IDs follow <code>06_docs/EVALUATION_SPEC.md</code>.</p>
</header>

<section>
  <h2>Summary</h2>
  <div class="key">
    <div><b>{S['detector_days']:,}</b><span>detector-days analysed (R1 Table 6: 1,275)</span></div>
    <div><b>{S['positive']:,}</b><span>with congestion, P &gt; 0 (R1: 992)</span></div>
    <div><b>{S['fit_sample']:,}</b><span>admitted to the f<sub>d</sub>, n fit</span></div>
    <div><b>{maxA:.0e}</b><span>largest relative difference, run A vs repository</span></div>
  </div>
  <div class="tw"><table><thead><tr><th>check</th><th>status</th><th>result</th></tr></thead><tbody>{vt}</tbody></table></div>
  <p>The published workflow, its saved outputs, and R1 Tables 4–8 are reproduced. The chain now starts from the raw ADOT files, with one documented gap in how the original preparation filled missing speed readings. Sections up to the audit report in-sample errors: they show that the code and the paper agree. E12 then refits on part of the dates: the parameters and errors hold on the reserved days. Whether QVDF predicts congestion from demand measured independently of the queue is not yet tested.</p>
</section>

<section>
  <h2>Method</h2>
  <div class="tw"><table><thead><tr><th>step</th><th>stage</th><th>input</th><th>output</th><th>rule</th></tr></thead><tbody>{pl}</tbody></table></div>
  <div class="formula">
    P<sub>obs</sub> = t3 − t0, &nbsp; v ≤ v<sub>co</sub> = 0.7 v<sub>f</sub> on the smoothed 15-min speed<br>
    D = Σ<sub>t0≤t≤t3</sub> q<sub>t</sub> (veh/lane), &nbsp; D/C in hours, &nbsp; μ<sub>ref</sub> = D / P<sub>obs</sub><br>
    P̂ = f<sub>d</sub> (D/C)<sup>n</sup>, &nbsp; v̂(t2) = v<sub>co</sub> / (1 + f<sub>p</sub> P̂<sup>s</sup>), &nbsp; μ̂ = D / P̂, &nbsp; v̄̂ = v<sub>co</sub> / (1 + α (D/C)<sup>β</sup>)<br>
    α = (8/15) f<sub>p</sub> f<sub>d</sub><sup>s</sup>, &nbsp; β = n s, &nbsp; w(t2) = 60 L (1/v(t2) − 1/v<sub>co</sub>) minutes
  </div>
</section>

<section>
  <div class="sec-head"><h2>Inputs</h2><span class="id">E1 · E2</span></div>
  <p>General-purpose lanes only (HOV and ramp lanes excluded), as R1 §5.1.1 states. Lanes and lengths match R1 Table 4.</p>
  {e1t}
  <h3>Raw ADOT files → link_performance.csv</h3>
  {e2t}
</section>

<section>
  <div class="sec-head"><h2>Reproduction against the repository and R1</h2><span class="id">E3 – E7b</span></div>
  <details><summary>E3 · output files, runs A and B against the repository</summary>{e3t}</details>
  <h3>E4 · Fundamental diagram (R1 Table 5)</h3>{e4t}
  <h3>E5 · Cutoff and speed definitions</h3>{e5t}
  <h3>E6 · Congestion statistics (R1 Table 6)</h3>{e6t}
  <h3>E7 · QVDF coefficients (R1 Table 7)</h3>{e7t}
  <details><summary>E7b · weekday profiles and inflow curvature γ (R1 Table 8)</summary>{e7bt}</details>
</section>

<section>
  <div class="sec-head"><h2>Calibration diagnostics</h2><span class="id">E8 · E9</span></div>
  <p>Population: the {S['positive']} detector-days with P &gt; 0.</p>
  {e8t_all}
  <figure><img src="{img('fig_calibration_scatter.png')}" alt="Scatter plots of detector-derived against QVDF values for duration, minimum speed, discharge and peak delay, coloured by detector.">
  <figcaption>Detector-derived (horizontal) against QVDF (vertical) values on the 992 congested detector-days; the dashed line is equality. The discharge panel repeats the duration error, because μ̂/μ = P<sub>obs</sub>/P̂. Detector 137 (n = 1.02) gives an almost constant μ̂ ≈ C/f<sub>d</sub>.</figcaption></figure>
  <details><summary>E8 by detector</summary>{e8t_det}</details>
  <h3>E9 · Subgroups</h3>{e9t}
  <p>Removing incomplete days lowers the discharge error. The peak-delay error stays near 1.48 min and about 41% WAPE, so incomplete days do not explain it.</p>
</section>

<section>
  <div class="sec-head"><h2>Which comparisons are independent</h2></div>
  {evt}
</section>

<section>
  <div class="sec-head"><h2>Detector-day trace</h2><span class="id">E11</span></div>
  <p>Detector {tr['detector']}, {tr['date']}: a complete weekday with P close to the detector's median, chosen by rule in <code>evaluate.py</code>.</p>
  <figure><img src="{img('fig_trace_det84.png')}" alt="Speed and flow profile of detector 84 with the cutoff line and the congestion window.">
  <figcaption>15-min speed, the trailing 5-interval smoothed speed used by the code, the cutoff, the detected window [t0, t3], and the flow per lane against C. The smoothed curve crosses the cutoff later than the raw speed at both ends.</figcaption></figure>
  {e11t}
</section>

<section>
  <div class="sec-head"><h2>Audit findings</h2><span class="id">E10</span></div>
  {e10t}
  <ul>{au}</ul>
</section>

{sec12}

</div>
"""
    open(os.path.join(DOC, "evaluation_report.html"), "w").write(page)

    md = [f"# Phoenix I-10 QVDF replication: evaluation report",
          "", "Generated by `02_code/scripts/build_report.py`; table IDs follow `EVALUATION_SPEC.md`.", "", "## Summary", "",
          "| check | status | result |", "|---|---|---|"] + [f"| {a} | {b} | {d} |" for a, b, d, _ in verdicts] + [
          "", "## E1 Data coverage", "", md_table(E1.drop(columns=["raw_lane_rows"]), nd=2),
          "", "## E2 Raw files → link_performance.csv", "", md_table(E2),
          "", "## E3 Output files", "", md_table(E3, nd=6),
          "", "## E4 Fundamental diagram (R1 Table 5)", "", md_table(E4),
          "", "## E5 Cutoff definitions", "", md_table(E5),
          "", "## E6 Congestion statistics (R1 Table 6)", "", md_table(E6),
          "", "## E7 QVDF coefficients (R1 Table 7)", "", md_table(E7),
          "", "## E7b Weekday profiles (R1 Table 8)", "", md_table(E7b, nd=2),
          "", "## E8 Calibration diagnostics (P > 0, in sample)", "", md_table(e8t),
          "", "![Detector-derived against QVDF values](../05_compare/eval/fig_calibration_scatter.png)", "",
          "*Detector-derived (horizontal) against QVDF (vertical) values on the congested detector-days; the dashed line is equality. The discharge panel repeats the duration error, because μ̂/μ = P_obs/P̂.*",
          "", "## E9 Subgroups", "", md_table(E9),
          "", "## E10 Anomalies", "", md_table(E10),
          "", f"## E11 Trace: detector {tr['detector']}, {tr['date']}", "", md_table(E11),
          "", f"![Speed and flow profile, detector {tr['detector']}, {tr['date']}](../05_compare/eval/fig_trace_det84.png)", "",
          "*15-min speed, 5-interval trailing smoothed speed, cutoff and the congestion episode on the trace day.*",
          "", "## Evidence types", "", md_table(evidence),
] + md12 + ["", "## Audit findings", ""] + [f"- **{a}.** {b}" for a, b in audit] + [""]
    open(os.path.join(DOC, "evaluation_report.md"), "w").write("\n".join(md))
    print("wrote evaluation_report.html and evaluation_report.md")


if __name__ == "__main__":
    main()
