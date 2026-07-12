"""Industrial engineering report — problem, solution, data tables, and SVG graphs."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any

from pipeflow_nexus.design.models import DesignProject, EngineeringReport, fluid_info


def build_report(
    project: DesignProject,
    plm: dict[str, Any] | None = None,
    twin_payload: dict[str, Any] | None = None,
) -> EngineeringReport:
    now = datetime.now(timezone.utc)
    if plm is None:
        try:
            from pipeflow_nexus.enterprise.plm_outputs import build_plm_outputs

            plm = build_plm_outputs(project, twin_payload)
        except Exception:
            plm = None

    if plm:
        md = _industrial_markdown(project, plm, now)
        html = _industrial_html(project, plm, now)
    else:
        md = _legacy_markdown(project, now)
        html = _md_to_simple_html(project.name, md)

    return EngineeringReport(
        title=f"Industrial Engineering Report — {project.name}",
        generated_at=now,
        markdown=md,
        html=html,
    )


def render_report_pdf(html: str, pdf_path: Path) -> Path | None:
    """Render industrial HTML report to PDF via headless Chrome. Returns path or None."""
    chrome = (
        shutil.which("google-chrome-stable")
        or shutil.which("google-chrome")
        or shutil.which("chromium-browser")
        or shutil.which("chromium")
    )
    if not chrome:
        return pdf_path if pdf_path.is_file() else None

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "report.html"
        html_path.write_text(html, encoding="utf-8")
        try:
            subprocess.run(
                [
                    chrome,
                    "--headless",
                    "--disable-gpu",
                    "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}",
                    html_path.as_uri(),
                ],
                check=True,
                capture_output=True,
                timeout=90,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
            return pdf_path if pdf_path.is_file() else None
    return pdf_path if pdf_path.is_file() else None


def _kv(label: str, value: Any, unit: str = "") -> str:
    if value is None or value == "":
        return f"- **{label}:** —"
    u = f" {unit}" if unit else ""
    return f"- **{label}:** {value}{u}"


def _section(title: str, rows: list[str]) -> list[str]:
    return ["", f"## {title}", ""] + rows + [""]


def _industrial_markdown(project: DesignProject, plm: dict[str, Any], now: datetime) -> str:
    """Markdown companion for the industrial HTML pack."""
    pi = plm["project_info"]
    route = plm["route"]
    hydro = plm["hydraulics"]
    cost = plm["cost"]
    ai = plm["ai_predictions"]
    scale = pi.get("scale", "transmission")

    lines = [
        f"# Industrial Engineering Report — {pi['project_name']}",
        "",
        f"**Document type:** Pipeline Lifecycle Management (PLM) Engineering Report  ",
        f"**Revision:** {pi.get('revision_number', 'A')}  ",
        f"**Date:** {pi.get('date', now.date().isoformat())}  ",
        f"**Generated:** {now.isoformat()}  ",
        f"**Standard:** {pi.get('design_standard', '—')}  ",
        "",
        "## 0. Executive Summary",
        "",
        f"This report documents the **need**, **engineering approach**, **calculated results**, "
        f"and **operational outlook** for **{pi['pipeline_name']}** "
        f"({scale} scale, {pi.get('pipeline_status', 'Design')} status).",
        "",
        _kv("Route length", route.get("total_pipeline_length_km"), "km"),
        _kv("Design flow", hydro.get("flow_rate_m3h") if isinstance(hydro, dict) else None, "m³/h"),
        _kv("Total head loss", hydro.get("head_loss_m") if isinstance(hydro, dict) else None, "m"),
        _kv("CAPEX", cost.get("total_capex_usd"), "USD"),
        _kv("Lifecycle cost", cost.get("lifecycle_cost_usd"), "USD"),
        _kv("AI health score", ai.get("ai_health_score")),
        _kv("Leak probability", ai.get("leak_probability")),
        "",
        "## 1. Problem Statement & Industrial Need",
        "",
        _problem_statement_md(project, plm),
        "",
        "## 2. How We Are Solving It",
        "",
        _solution_approach_md(project, plm),
        "",
        "## 3–20. Engineering & Business Outputs",
        "",
        "See the HTML industrial pack for full tables, KPI dashboards, and graphs "
        "(elevation profile, pressure profile, head loss, pump curve).",
        "",
        "Open: `/design/projects/{id}/report?format=html`",
        "",
        "## Disclaimer",
        "",
        "Results combine measured twin telemetry with engineering models and rule-based estimates. "
        "Verify against ASME / API / ISO / NACE before construction or operational decisions.",
        "",
        "## Detailed Data Tables",
        "",
    ]

    for title, key in [
        ("Project Information", "project_info"),
        ("Route", "route"),
        ("Environment", "environment"),
        ("Fluid", "fluid"),
        ("Pipe Specification", "pipe_specification"),
        ("Hydraulics", "hydraulics"),
        ("Thermal", "thermal"),
        ("Structural", "structural"),
        ("Materials", "materials"),
        ("Pumps", "pumps"),
        ("Valves", "valves"),
        ("AI Predictions", "ai_predictions"),
        ("Digital Twin", "digital_twin"),
        ("Leak Detection", "leak_detection"),
        ("Asset Health", "asset_health"),
        ("Construction", "construction"),
        ("Cost", "cost"),
        ("Environmental Impact", "environmental_impact"),
        ("Compliance", "compliance"),
        ("Operations", "operations"),
    ]:
        block = plm.get(key)
        if not isinstance(block, dict):
            continue
        rows = []
        for k, v in block.items():
            if isinstance(v, (dict, list)):
                continue
            rows.append(_kv(k.replace("_", " ").title(), v))
        lines += _section(title, rows)

    return "\n".join(lines)


def _problem_statement_md(project: DesignProject, plm: dict[str, Any]) -> str:
    pi = plm["project_info"]
    route = plm["route"]
    fluid = plm["fluid"]
    scale = str(pi.get("scale", project.scale))
    length = route.get("total_pipeline_length_km") or 0
    if scale == "household":
        need = (
            f"Provide a safe, code-aligned **building / household** piping design for "
            f"**{fluid.get('fluid_type', 'water')}** service over approximately **{length:.3f} km** "
            f"({length * 1000:.1f} m), with correct small-bore sizing, velocity control, and material selection "
            f"(PEX / copper / CPVC class) for a design life of **{pi.get('design_life_years', 30)} years**."
        )
    elif scale == "distribution":
        need = (
            f"Deliver a **distribution-network** pipeline for **{fluid.get('fluid_type')}** with reliable "
            f"delivery pressure, manageable head loss, and maintainable assets over **{length:.2f} km**."
        )
    else:
        need = (
            f"Design and operate a **transmission** corridor for **{fluid.get('fluid_type')}** spanning "
            f"**{length:.2f} km**, meeting **{pi.get('design_standard')}**, with quantified hydraulics, "
            f"structural margins, environmental risks, CAPEX/OPEX, and live twin monitoring."
        )
    challenges = [
        "Route geometry and elevation change drive static + friction head.",
        "Fluid properties and temperature set viscosity, density, and phase behaviour.",
        "Pipe diameter / schedule must balance velocity, pressure drop, CAPEX, and energy.",
        "Environment (soil, flood, corrosion) drives coating and CP strategy.",
        "Operations need live pressure visibility, leak risk, and maintenance priority.",
    ]
    bullets = "\n".join(f"- {c}" for c in challenges)
    return f"{need}\n\n**Key engineering challenges**\n\n{bullets}"


def _solution_approach_md(project: DesignProject, plm: dict[str, Any]) -> str:
    return "\n".join(
        [
            "PipeFlow Nexus solves the need with an integrated PLM workflow:",
            "",
            "1. **GIS / Designer** — capture route waypoints (draw or import GeoJSON/KML/DXF).",
            "2. **Elevation** — sample profile (API or synthetic) for static head.",
            "3. **Fluid & design basis** — medium, flow, pressure, temperature, life, budget.",
            "4. **Material & sizing** — scored recommendations + NPS/Schedule/SDR sizing.",
            "5. **Hydraulics** — Darcy–Weisbach segment solve (Re, f, Δh, ΔP, HGL/EGL).",
            "6. **Derived engineering** — thermal, structural (Barlow / von Mises), pumps, valves, surge.",
            "7. **Enterprise pack** — BOM, cost, compliance, AI risk, twin telemetry, ops KPIs.",
            "8. **Digital twin** — live sensors and alarms for operational assurance.",
            "",
            "Primary hydraulic engine: **Darcy–Weisbach**. Hazen–Williams is reported as an "
            "equivalent estimate for waterworks comparison.",
        ]
    )


def _svg_polyline(
    points: list[tuple[float, float]],
    *,
    width: int = 640,
    height: int = 220,
    stroke: str = "#6d28d9",
    title: str = "",
    x_label: str = "",
    y_label: str = "",
) -> str:
    if len(points) < 2:
        return f"<p class='muted'>No chart data for {escape(title or 'series')}.</p>"
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max(max_x - min_x, 1e-9)
    span_y = max(max_y - min_y, 1e-9)
    pad_l, pad_r, pad_t, pad_b = 52, 16, 28, 36

    def sx(x: float) -> float:
        return pad_l + (x - min_x) / span_x * (width - pad_l - pad_r)

    def sy(y: float) -> float:
        return height - pad_b - (y - min_y) / span_y * (height - pad_t - pad_b)

    poly = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in points)
    grid = []
    for i in range(5):
        yy = pad_t + i * (height - pad_t - pad_b) / 4
        val = max_y - i * span_y / 4
        grid.append(
            f"<line x1='{pad_l}' x2='{width - pad_r}' y1='{yy:.1f}' y2='{yy:.1f}' "
            f"stroke='#e5e7eb' stroke-width='1'/>"
            f"<text x='{pad_l - 6}' y='{yy + 4:.1f}' text-anchor='end' class='chart-label'>{val:.2g}</text>"
        )
    return f"""
    <figure class="chart">
      <figcaption>{escape(title)}</figcaption>
      <svg viewBox="0 0 {width} {height}" width="100%" height="{height}" role="img" aria-label="{escape(title)}">
        <rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff" stroke="#d0d4dc"/>
        {''.join(grid)}
        <polyline fill="none" stroke="{stroke}" stroke-width="2.5" points="{poly}"/>
        <text x="{width/2:.0f}" y="{height - 8}" text-anchor="middle" class="chart-label">{escape(x_label)}</text>
        <text x="14" y="{height/2:.0f}" text-anchor="middle" transform="rotate(-90 14 {height/2:.0f})" class="chart-label">{escape(y_label)}</text>
      </svg>
    </figure>
    """


def _charts_html(plm: dict[str, Any], project: DesignProject) -> str:
    hydro = plm.get("hydraulics") or {}
    elev = (plm.get("route") or {}).get("elevation_profile") or {}
    pumps = plm.get("pumps") or {}
    parts: list[str] = ["<h2>Engineering Graphs</h2>"]

    # Elevation
    elev_pts = elev.get("points") or []
    if elev_pts and project.elevation:
        # station approx from cumulative
        epoints: list[tuple[float, float]] = []
        # use hydraulics stations if available else index
        segs = hydro.get("segments") if isinstance(hydro, dict) else None
        if project.elevation and project.elevation.points:
            # build station from elevation path length roughly via segment ends
            if project.hydraulics and project.hydraulics.segments:
                stations = [0.0] + [s.station_end_m / 1000 for s in project.hydraulics.segments]
                # map elevation points evenly if counts differ
                pts = project.elevation.points
                for i, p in enumerate(pts):
                    if p.elev_m is None:
                        continue
                    t = i / max(1, len(pts) - 1)
                    st = stations[-1] * t if stations else float(i)
                    epoints.append((st, float(p.elev_m)))
            else:
                for i, p in enumerate(project.elevation.points):
                    if p.elev_m is not None:
                        epoints.append((float(i), float(p.elev_m)))
        if epoints:
            parts.append(
                _svg_polyline(
                    epoints,
                    title="Elevation profile",
                    x_label="Station (km)",
                    y_label="Elevation (m)",
                    stroke="#475569",
                )
            )

    # Pressure / head loss from segments
    segs = []
    if isinstance(hydro, dict):
        segs = hydro.get("segments") or []
    if not segs and project.hydraulics:
        segs = [s.model_dump(mode="json") for s in project.hydraulics.segments]

    if segs:
        press = []
        head = []
        for s in segs:
            st = float(s.get("station_end_m", 0)) / 1000.0
            pe = s.get("pressure_end_pa")
            if pe is not None:
                press.append((st, float(pe) / 1e5))
            head.append((st, float(s.get("cumulative_head_loss_m", 0))))
        if press:
            parts.append(
                _svg_polyline(
                    press,
                    title="Pressure along route",
                    x_label="Station (km)",
                    y_label="Pressure (bar)",
                    stroke="#6d28d9",
                )
            )
        if head:
            parts.append(
                _svg_polyline(
                    head,
                    title="Cumulative head loss",
                    x_label="Station (km)",
                    y_label="Head loss (m)",
                    stroke="#7c3aed",
                )
            )

    # Pump curve
    curve = pumps.get("pump_curve") if isinstance(pumps, dict) else None
    if curve:
        pts = [(float(p["flow_m3h"]), float(p["head_m"])) for p in curve]
        parts.append(
            _svg_polyline(
                pts,
                title="Pump curve (estimated) with duty region",
                x_label="Flow (m³/h)",
                y_label="Head (m)",
                stroke="#4c1d95",
            )
        )

    if len(parts) == 1:
        parts.append("<p class='muted'>Run Analyze to populate engineering graphs.</p>")
    return "\n".join(parts)


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    th = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = []
    for row in rows:
        tds = "".join(f"<td>{escape(str(c))}</td>" for c in row)
        body.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def _dl(items: list[tuple[str, Any]]) -> str:
    rows = []
    for k, v in items:
        if v is None or v == "":
            v = "—"
        if isinstance(v, float):
            v = f"{v:.4g}"
        rows.append(f"<div class='kv'><span>{escape(k)}</span><strong>{escape(str(v))}</strong></div>")
    return f"<div class='kv-grid'>{''.join(rows)}</div>"


def _industrial_html(project: DesignProject, plm: dict[str, Any], now: datetime) -> str:
    pi = plm["project_info"]
    route = plm["route"]
    env = plm["environment"]
    fluid = plm["fluid"]
    pipe = plm["pipe_specification"]
    hydro = plm["hydraulics"] if isinstance(plm["hydraulics"], dict) else {}
    thermal = plm["thermal"]
    struct = plm["structural"] if isinstance(plm["structural"], dict) else {}
    mats = plm["materials"] if isinstance(plm["materials"], dict) else {}
    pumps = plm["pumps"] if isinstance(plm["pumps"], dict) else {}
    valves = plm["valves"]
    ai = plm["ai_predictions"]
    twin = plm["digital_twin"]
    leak = plm["leak_detection"]
    health = plm["asset_health"]
    const = plm["construction"]
    cost = plm["cost"]
    eimp = plm["environmental_impact"]
    comp = plm["compliance"]
    ops = plm["operations"]
    cards = plm.get("dashboard_cards") or []

    problem_html = escape(_problem_statement_md(project, plm)).replace("\n\n", "</p><p>").replace("\n", "<br/>")
    solution_html = escape(_solution_approach_md(project, plm)).replace("\n\n", "</p><p>").replace("\n", "<br/>")

    card_html = "".join(
        f"<div class='card'><span>{escape(str(c.get('label')))}</span>"
        f"<strong>{escape(str(c.get('value')))} {escape(str(c.get('unit') or ''))}</strong></div>"
        for c in cards
    )

    seg_rows = []
    for i, s in enumerate(hydro.get("segments") or []):
        if isinstance(s, dict):
            seg_rows.append(
                [
                    i + 1,
                    f"{float(s.get('station_end_m', 0))/1000:.2f}",
                    f"{float(s.get('length_m', 0)):.0f}",
                    f"{float(s.get('velocity_m_s', 0)):.2f}",
                    f"{float(s.get('reynolds', 0)):.2e}",
                    f"{float(s.get('friction_factor', 0)):.4f}",
                    f"{float(s.get('head_loss_m', 0)):.2f}",
                    f"{float(s['pressure_end_pa'])/1e5:.2f}" if s.get("pressure_end_pa") is not None else "—",
                ]
            )

    css = """
    :root { --ink:#111827; --muted:#4b5563; --line:#d0d4dc; --accent:#6d28d9; --bg:#f3f4f6; --panel:#fff; }
    * { box-sizing: border-box; }
    body { margin:0; font-family: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif; color:var(--ink);
      background: linear-gradient(180deg,#eceef2,#f7f8fa); line-height:1.45; }
    .sheet { max-width: 980px; margin: 1.5rem auto 3rem; background:var(--panel); border:1px solid var(--line);
      box-shadow: 0 1px 2px rgba(17,24,39,.06), 0 8px 24px rgba(17,24,39,.06); }
    .cover { padding: 2rem 2.2rem 1.5rem; border-bottom: 4px solid var(--accent);
      background: linear-gradient(135deg,#f5f3ff,#fff 55%); }
    .cover .eyebrow { text-transform:uppercase; letter-spacing:.12em; font-size:.72rem; color:var(--accent); font-weight:700; }
    .cover h1 { margin:.35rem 0 .2rem; font-size:1.75rem; letter-spacing:-.02em; }
    .cover .meta { color:var(--muted); font-size:.9rem; }
    .badge-row { display:flex; flex-wrap:wrap; gap:.4rem; margin-top:.85rem; }
    .badge { border:1px solid var(--line); padding:.25rem .55rem; font-size:.72rem; font-weight:650;
      text-transform:uppercase; letter-spacing:.04em; background:#f8fafc; }
    .badge.accent { background:var(--accent); color:#fff; border-color:#4c1d95; }
    .body { padding: 1.5rem 2.2rem 2.2rem; }
    h2 { margin: 1.75rem 0 .65rem; font-size:1.15rem; color:#4c1d95; border-bottom:1px solid var(--line); padding-bottom:.35rem; }
    h3 { margin: 1.1rem 0 .45rem; font-size:.95rem; }
    p { margin: .45rem 0 .7rem; color:var(--ink); }
    .muted { color:var(--muted); }
    .cards { display:grid; grid-template-columns: repeat(auto-fill,minmax(140px,1fr)); gap:.55rem; margin: .85rem 0 1.1rem; }
    .card { border:1px solid var(--line); border-top:3px solid var(--accent); padding:.55rem .65rem; background:#fafafa; }
    .card span { display:block; font-size:.68rem; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); font-weight:650; }
    .card strong { font-size:.95rem; font-family: "IBM Plex Mono", ui-monospace, monospace; }
    .kv-grid { display:grid; grid-template-columns: repeat(auto-fill,minmax(220px,1fr)); gap:.35rem .75rem; margin:.5rem 0 1rem; }
    .kv { display:flex; justify-content:space-between; gap:.75rem; border-bottom:1px dashed #e5e7eb; padding:.28rem 0; font-size:.86rem; }
    .kv span { color:var(--muted); }
    table { width:100%; border-collapse:collapse; font-size:.82rem; font-family: "IBM Plex Mono", ui-monospace, monospace; margin:.5rem 0 1rem; }
    th, td { border-bottom:1px solid var(--line); padding:.4rem .45rem; text-align:right; }
    th { background:#f7f8fa; color:var(--muted); text-transform:uppercase; font-size:.68rem; letter-spacing:.04em; }
    td:first-child, th:first-child { text-align:left; }
    .chart { margin: .75rem 0 1.25rem; }
    .chart figcaption { font-size:.8rem; font-weight:700; margin-bottom:.35rem; color:#374151; }
    .chart-label { fill:#6b7280; font-size:10px; font-family: "IBM Plex Sans", sans-serif; }
    .callout { border-left:4px solid var(--accent); background:#f5f3ff; padding:.75rem 1rem; margin: .85rem 0; }
    .footer { margin-top:2rem; padding-top:1rem; border-top:1px solid var(--line); font-size:.8rem; color:var(--muted); }
    @media print { body { background:#fff; } .sheet { box-shadow:none; border:0; margin:0; max-width:none; } }
    """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>{escape(pi.get('project_name', project.name))} — Industrial Engineering Report</title>
  <style>{css}</style>
</head>
<body>
  <article class="sheet">
    <header class="cover">
      <div class="eyebrow">PipeFlow Nexus Enterprise · Industrial PLM Report</div>
      <h1>{escape(str(pi.get('pipeline_name') or pi.get('project_name')))}</h1>
      <div class="meta">
        Client: {escape(str(pi.get('client')))} · Engineer: {escape(str(pi.get('engineer')))} ·
        Rev {escape(str(pi.get('revision_number')))} · {escape(str(pi.get('date')))} ·
        Standard: {escape(str(pi.get('design_standard')))}
      </div>
      <div class="badge-row">
        <span class="badge accent">{escape(str(pi.get('pipeline_status')))}</span>
        <span class="badge">{escape(str(pi.get('scale')))}</span>
        <span class="badge">{escape(str(fluid.get('fluid_type')))}</span>
        <span class="badge">{escape(str(route.get('total_pipeline_length_km')))} km</span>
        <span class="badge">Generated {escape(now.strftime('%Y-%m-%d %H:%M UTC'))}</span>
      </div>
    </header>

    <div class="body">
      <h2>Executive Dashboard</h2>
      <div class="cards">{card_html}</div>

      <h2>1. Problem Statement &amp; Industrial Need</h2>
      <div class="callout"><p>{problem_html}</p></div>

      <h2>2. How We Are Solving It</h2>
      <p>{solution_html}</p>

      <h2>3. Project Information</h2>
      {_dl([
        ("Project name", pi.get("project_name")),
        ("Client", pi.get("client")),
        ("Pipeline ID", pi.get("pipeline_id")),
        ("Design life (y)", pi.get("design_life_years")),
        ("Budget tier", pi.get("budget_tier")),
        ("Status", pi.get("pipeline_status")),
      ])}

      <h2>4. Route Information</h2>
      {_dl([
        ("Length (km)", route.get("total_pipeline_length_km")),
        ("Segments", route.get("number_of_segments")),
        ("Highest elev (m)", route.get("highest_elevation_m")),
        ("Lowest elev (m)", route.get("lowest_elevation_m")),
        ("Avg slope (%)", route.get("average_slope_pct")),
        ("River / road / rail crossings", f"{route.get('river_crossings')} / {route.get('road_crossings')} / {route.get('railway_crossings')}"),
      ])}

      {_charts_html(plm, project)}

      <h2>5. Environmental Results</h2>
      {_dl([
        ("Climate zone", env.get("climate_zone")),
        ("Soil", env.get("soil_type")),
        ("Soil pH", env.get("soil_ph")),
        ("Resistivity (Ω·m)", env.get("soil_resistivity_ohm_m")),
        ("Flood / landslide / seismic", f"{env.get('flood_risk')} / {env.get('landslide_risk')} / {env.get('earthquake_zone')}"),
        ("Corrosion risk", env.get("corrosion_risk")),
        ("Ambient T (°C)", env.get("ambient_temperature_c")),
        ("Groundwater (m)", env.get("groundwater_level_m")),
        ("Wind (m/s) / UV", f"{env.get('wind_load_m_s')} / {env.get('uv_exposure_index')}"),
      ])}

      <h2>6. Fluid Properties</h2>
      {_dl([
        ("Type / phase", f"{fluid.get('fluid_type')} / {fluid.get('phase')}"),
        ("Density (kg/m³)", fluid.get("density_kg_m3")),
        ("Dynamic viscosity (Pa·s)", fluid.get("dynamic_viscosity_pa_s")),
        ("Kinematic viscosity (m²/s)", fluid.get("kinematic_viscosity_m2s")),
        ("Specific gravity", fluid.get("specific_gravity")),
        ("Vapor pressure (Pa)", fluid.get("vapor_pressure_pa")),
        ("Cp / k", f"{fluid.get('heat_capacity_j_kg_k')} / {fluid.get('thermal_conductivity_w_m_k')}"),
      ])}

      <h2>7. Pipe Specification</h2>
      {_dl([
        ("Material", pipe.get("material")),
        ("Schedule / class", f"{pipe.get('pipe_schedule')} / {pipe.get('pipe_class')}"),
        ("DN / ID / OD (mm)", f"{pipe.get('nominal_diameter_dn')} / {pipe.get('internal_diameter_mm')} / {pipe.get('outer_diameter_mm')}"),
        ("Wall (mm)", pipe.get("wall_thickness_mm")),
        ("Roughness (m)", pipe.get("roughness_m")),
        ("Coating / lining", f"{pipe.get('coating_type')} / {pipe.get('lining_type')}"),
        ("Weight (kg/m) / total (t)", f"{pipe.get('weight_per_meter_kg')} / {pipe.get('total_pipe_weight_t')}"),
      ]) if pipe.get('status') != 'pending_solve' else "<p class='muted'>Pipe sizing pending — run Analyze.</p>"}

      <h2>8. Hydraulic Results</h2>
      {_dl([
        ("Flow (m³/h)", hydro.get("flow_rate_m3h")),
        ("Mass flow (kg/s)", hydro.get("mass_flow_rate_kg_s")),
        ("Velocity (m/s)", hydro.get("velocity_m_s")),
        ("Reynolds / f", f"{hydro.get('reynolds_number')} / {hydro.get('friction_factor')}"),
        ("Pin / Pout (bar)", f"{hydro.get('pressure_inlet_bar')} / {hydro.get('pressure_outlet_bar')}"),
        ("ΔP (bar) / head loss (m)", f"{hydro.get('pressure_drop_bar')} / {hydro.get('head_loss_m')}"),
        ("Static / dynamic / total head (m)", f"{hydro.get('static_head_m')} / {hydro.get('dynamic_head_m')} / {hydro.get('total_head_m')}"),
        ("Pump power (kW) / η", f"{hydro.get('pump_power_kw')} / {hydro.get('pump_efficiency')}"),
        ("NPSHa / NPSHr / cavitation", f"{hydro.get('npsh_available_m')} / {hydro.get('npsh_required_m')} / {hydro.get('cavitation_risk')}"),
        ("Water hammer / surge (bar)", f"{hydro.get('water_hammer_pressure_bar')} / {hydro.get('surge_pressure_bar')}"),
        ("Transit / residence (s)", f"{hydro.get('transit_time_s')} / {hydro.get('residence_time_s')}"),
      ]) if hydro.get('status') != 'pending_solve' else "<p class='muted'>Hydraulics pending — run Analyze.</p>"}

      {(_table(
          ["#", "Station km", "L m", "V", "Re", "f", "Δh m", "P bar"],
          seg_rows,
      ) if seg_rows else "")}

      <h2>9. Thermal Analysis</h2>
      {_dl([
        ("Fluid / wall T (°C)", f"{thermal.get('fluid_temperature_c')} / {thermal.get('pipe_wall_temperature_c')}"),
        ("Heat loss / gain (W)", f"{thermal.get('heat_loss_w')} / {thermal.get('heat_gain_w')}"),
        ("Insulation η", thermal.get("insulation_efficiency")),
        ("Ambient T (°C)", thermal.get("ambient_temperature_c")),
        ("Gradient (°C/km)", thermal.get("temperature_gradient_c_per_km")),
      ])}

      <h2>10. Structural Results</h2>
      {_dl([
        ("Hoop / long / von Mises (MPa)", f"{struct.get('hoop_stress_mpa')} / {struct.get('longitudinal_stress_mpa')} / {struct.get('von_mises_stress_mpa')}"),
        ("Allowable (MPa) / SF", f"{struct.get('maximum_allowable_stress_mpa')} / {struct.get('safety_factor')}"),
        ("Thermal expansion (m)", struct.get("thermal_expansion_m")),
        ("Anchor / support (N)", f"{struct.get('anchor_loads_n')} / {struct.get('support_loads_n')}"),
        ("Deflection (m)", struct.get("pipe_deflection_m")),
      ]) if struct.get('status') != 'pending_solve' else "<p class='muted'>Structural estimates pending — run Analyze.</p>"}

      <h2>11. Material Recommendation</h2>
      {_dl([
        ("Recommended", mats.get("recommended_material")),
        ("Corrosion / strength / cost ( /5)", f"{mats.get('corrosion_resistance_rating')} / {mats.get('strength_rating')} / {mats.get('cost_rating')}"),
        ("Expected life (y)", mats.get("expected_life_years")),
        ("Maintenance interval (y)", mats.get("maintenance_interval_years")),
        ("Coating", mats.get("coating_recommendation")),
        ("CP", mats.get("cathodic_protection_recommendation")),
      ]) if mats.get('status') != 'pending_solve' else "<p class='muted'>Materials pending — run Analyze.</p>"}

      <h2>12. Pump &amp; Valve Results</h2>
      {_dl([
        ("Pump type / RPM / motor kW", f"{pumps.get('pump_type')} / {pumps.get('rpm')} / {pumps.get('motor_size_kw')}"),
        ("Duty", pumps.get("duty_point")),
        ("Efficiency / power / energy $/yr", f"{pumps.get('efficiency')} / {pumps.get('power_consumption_kw')} / {pumps.get('annual_energy_cost_usd')}"),
        ("Valve type / DN / opening %", f"{valves.get('valve_type')} / {valves.get('valve_diameter_dn')} / {valves.get('opening_percentage')}"),
        ("Valve ΔP (bar) / closing (s)", f"{valves.get('pressure_drop_across_valve_bar')} / {valves.get('closing_time_s')}"),
        ("Actuator", valves.get("recommended_actuator")),
      ])}

      <h2>13. AI Predictions &amp; Leak Detection</h2>
      {_dl([
        ("Leak / burst probability", f"{ai.get('leak_probability')} / {ai.get('burst_probability')}"),
        ("Corrosion index / RUL (y)", f"{ai.get('corrosion_index')} / {ai.get('remaining_useful_life_years')}"),
        ("Pump / valve fail P", f"{ai.get('pump_failure_probability')} / {ai.get('valve_failure_probability')}"),
        ("Sensor health / energy score", f"{ai.get('sensor_health_pct')} / {ai.get('energy_optimization_score')}"),
        ("Demand (m³/d) / maint. priority", f"{ai.get('demand_forecast_m3_day')} / {ai.get('maintenance_priority')}"),
        ("AI health score", ai.get("ai_health_score")),
        ("Leak detected / location", f"{leak.get('detected')} / {leak.get('leak_location')}"),
        ("Leak size / rate / severity", f"{leak.get('estimated_leak_size_mm')} mm / {leak.get('leak_rate_m3h')} m³/h / {leak.get('severity')}"),
        ("Response", leak.get("recommended_response")),
      ])}

      <h2>14. Digital Twin (Live Snapshot)</h2>
      {_dl([
        ("Pressure (bar)", twin.get("live_pressure_bar")),
        ("Temperature (°C)", twin.get("live_temperature_c")),
        ("Velocity / flow", f"{twin.get('live_velocity_m_s')} m/s / {twin.get('live_flow_rate_m3s')} m³/s"),
        ("Alarms active / total", f"{(twin.get('alarm_status') or {}).get('active')} / {(twin.get('alarm_status') or {}).get('total')}"),
        ("Flow direction / GPS", f"{twin.get('flow_direction')} / {twin.get('gps_location')}"),
        ("Compressor", twin.get("compressor_status")),
      ])}

      <h2>15. Asset Health</h2>
      {_dl([
        ("Overall / pipe / pump / valve (%)", f"{health.get('overall_system_health')} / {health.get('pipe_health_score')} / {health.get('pump_health_score')} / {health.get('valve_health_score')}"),
        ("Corrosion %", health.get("corrosion_percentage")),
        ("Wall remaining (mm)", health.get("wall_thickness_remaining_mm")),
        ("Inspection due", health.get("inspection_due_date")),
      ])}

      <h2>16. Construction &amp; Cost</h2>
      {_dl([
        ("Steel (t) / welds / excav (m³)", f"{const.get('total_steel_required_t')} / {const.get('number_of_welds')} / {const.get('excavation_volume_m3')}"),
        ("Labor / equipment hours", f"{const.get('labor_hours')} / {const.get('equipment_hours')}"),
        ("Duration (weeks)", const.get("construction_duration_weeks")),
        ("Pipe / valve / pump $", f"{cost.get('pipe_cost_usd')} / {cost.get('valve_cost_usd')} / {cost.get('pump_cost_usd')}"),
        ("CAPEX / OPEX/yr / energy/yr", f"{cost.get('total_capex_usd')} / {cost.get('annual_opex_usd')} / {cost.get('energy_cost_usd_yr')}"),
        ("Lifecycle cost $", cost.get("lifecycle_cost_usd")),
      ])}

      <h2>17. Environmental Impact &amp; Compliance</h2>
      {_dl([
        ("Carbon (tCO₂e)", eimp.get("carbon_footprint_tco2e")),
        ("Water (m³) / noise (dB) / land (ha)", f"{eimp.get('water_usage_m3')} / {eimp.get('noise_impact_db')} / {eimp.get('land_disturbance_ha')}"),
        ("Env risk score", eimp.get("environmental_risk_score")),
        ("ASME / API / ISO / NACE", f"{comp.get('asme_compliance')} / {comp.get('api_compliance')} / {comp.get('iso_compliance')} / {comp.get('nace_compliance')}"),
        ("Safety margin / overall", f"{comp.get('safety_margin')} / {comp.get('overall')}"),
      ])}

      <h2>18. Operations KPIs</h2>
      {_dl([
        ("Throughput design / current (m³/d)", f"{ops.get('total_throughput_m3_day_design')} / {ops.get('current_throughput_m3_day')}"),
        ("Availability % / downtime h", f"{ops.get('pipeline_availability_pct')} / {ops.get('downtime_h_today')}"),
        ("MTBF / MTTR (h)", f"{ops.get('mtbf_h')} / {ops.get('mttr_h')}"),
        ("Energy / pump η / utilization %", f"{ops.get('energy_efficiency_pct')} / {ops.get('pump_efficiency_pct')} / {ops.get('system_utilization_pct')}"),
        ("Alarms / incidents / backlog", f"{ops.get('alarm_count')} / {ops.get('active_incidents')} / {ops.get('maintenance_backlog')}"),
      ])}

      <div class="footer">
        <p><strong>Disclaimer.</strong> This industrial PLM report combines design calculations, rule-based enterprise models,
        and live twin telemetry. It is intended for engineering review and decision support.
        Validate against applicable codes and site-specific data before construction or operational changes.</p>
        <p>PipeFlow Nexus Enterprise · Report ID {escape(str(pi.get('pipeline_id')))} · {escape(now.isoformat())}</p>
      </div>
    </div>
  </article>
</body>
</html>
"""
    return html


def _legacy_markdown(project: DesignProject, now: datetime) -> str:
    fluid = fluid_info(project.medium)
    return "\n".join(
        [
            f"# Preliminary Engineering Report — {project.name}",
            "",
            f"Generated: {now.isoformat()}",
            "",
            "## Design Basis",
            "",
            f"- **Fluid:** {fluid.label}",
            f"- **Flow:** {project.flow_m3s:.4f} m³/s",
            "",
            "Run Analyze to unlock the full industrial PLM report.",
            "",
        ]
    )


def _md_to_simple_html(title: str, markdown: str) -> str:
    body_lines: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("# "):
            body_lines.append(f"<h1>{escape(line[2:])}</h1>")
        elif line.startswith("## "):
            body_lines.append(f"<h2>{escape(line[3:])}</h2>")
        elif line.startswith("- "):
            body_lines.append(f"<li>{escape(line[2:])}</li>")
        elif line.strip() == "":
            body_lines.append("<br/>")
        else:
            body_lines.append(f"<p>{escape(line)}</p>")
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/>"
        f"<title>{escape(title)}</title></head><body>"
        + "\n".join(body_lines)
        + "</body></html>"
    )
