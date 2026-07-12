"""Research-paper style software report for PipeFlow Nexus.

Distinct from the industrial pipeline engineering report: this document
presents the software system as a technical paper (abstract, methods,
algorithms, evaluation, references).
"""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from pathlib import Path


VERSION = "0.1.0"
PRODUCT = "PipeFlow Nexus"
PAPER_ID = "PFN-TR-2026-01"


def build_software_report_html() -> str:
    now = datetime.now(timezone.utc)
    date_long = now.strftime("%d %B %Y")
    date_iso = now.strftime("%Y-%m-%d")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>{PRODUCT}: An Integrated Pipeline Digital Twin and PLM Workbench — Technical Paper</title>
  <link rel="preconnect" href="https://fonts.googleapis.com"/>
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
  <link href="https://fonts.googleapis.com/css2?family=Libre+Baskerville:ital,wght@0,400;0,700;1,400&family=Source+Sans+3:wght@400;600;700&family=Source+Code+Pro:wght@400;600&display=swap" rel="stylesheet"/>
  <style>
    :root {{
      --ink: #111;
      --muted: #444;
      --rule: #222;
      --bg: #f3f1ea;
      --paper: #fffcf7;
      --accent: #1a365d;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: "Libre Baskerville", "Times New Roman", Times, serif;
      font-size: 11.5pt;
      line-height: 1.65;
    }}
    .page {{
      max-width: 820px;
      margin: 1.5rem auto 3rem;
      background: var(--paper);
      border: 1px solid #d4d0c4;
      box-shadow: 0 8px 28px rgba(0,0,0,0.08);
      padding: 2.75rem 3rem 3.5rem;
    }}
    @media (max-width: 720px) {{
      .page {{ margin: 0; border: none; box-shadow: none; padding: 1.25rem 1rem 2.5rem; }}
    }}
    .journal {{
      font-family: "Source Sans 3", sans-serif;
      text-transform: uppercase;
      letter-spacing: 0.14em;
      font-size: 0.72rem;
      color: var(--accent);
      text-align: center;
      margin: 0 0 1.25rem;
      font-weight: 700;
    }}
    h1.title {{
      font-size: 1.55rem;
      line-height: 1.3;
      text-align: center;
      margin: 0 0 1rem;
      font-weight: 700;
    }}
    .authors {{
      text-align: center;
      font-size: 0.95rem;
      margin: 0 0 0.35rem;
    }}
    .affil {{
      text-align: center;
      font-size: 0.82rem;
      color: var(--muted);
      font-style: italic;
      margin: 0 0 0.9rem;
    }}
    .meta-line {{
      font-family: "Source Sans 3", sans-serif;
      text-align: center;
      font-size: 0.78rem;
      color: var(--muted);
      margin: 0 0 1.5rem;
    }}
    hr.rule {{
      border: none;
      border-top: 1.5px solid var(--rule);
      margin: 1rem 0 1.25rem;
    }}
    h2 {{
      font-size: 1.05rem;
      margin: 1.6rem 0 0.55rem;
      font-weight: 700;
    }}
    h3 {{
      font-size: 0.98rem;
      margin: 1.1rem 0 0.4rem;
      font-weight: 700;
      font-style: italic;
    }}
    p {{ margin: 0.55rem 0; text-align: justify; hyphens: auto; }}
    .abstract {{
      margin: 0.5rem 0 1rem;
      padding: 0.85rem 1rem;
      border-left: 3px solid var(--accent);
      background: #f7f4ec;
    }}
    .abstract .label {{
      font-family: "Source Sans 3", sans-serif;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      font-size: 0.78rem;
      display: block;
      margin-bottom: 0.35rem;
    }}
    .keywords {{
      font-size: 0.9rem;
      margin: 0.4rem 0 0.2rem;
    }}
    .keywords strong {{ font-family: "Source Sans 3", sans-serif; font-size: 0.82rem; }}
    ol.toc {{
      font-family: "Source Sans 3", sans-serif;
      font-size: 0.9rem;
      columns: 2;
      gap: 1.5rem;
      padding-left: 1.2rem;
    }}
    ol.toc a {{ color: var(--accent); text-decoration: none; }}
    ol.toc a:hover {{ text-decoration: underline; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
      margin: 0.7rem 0 0.4rem;
      font-family: "Source Sans 3", sans-serif;
    }}
    caption {{
      caption-side: bottom;
      text-align: left;
      font-family: "Libre Baskerville", serif;
      font-size: 0.82rem;
      font-style: italic;
      color: var(--muted);
      padding-top: 0.4rem;
    }}
    th, td {{
      border: 1px solid #bbb;
      padding: 0.4rem 0.5rem;
      text-align: left;
      vertical-align: top;
    }}
    th {{ background: #efebe3; font-weight: 700; }}
    figure {{
      margin: 1.1rem 0;
      text-align: center;
    }}
    figure svg {{
      max-width: 100%;
      height: auto;
      border: 1px solid #ddd;
      background: #fff;
    }}
    figcaption {{
      font-size: 0.82rem;
      font-style: italic;
      color: var(--muted);
      margin-top: 0.45rem;
      text-align: left;
    }}
    ul, ol {{ margin: 0.4rem 0 0.6rem; padding-left: 1.3rem; }}
    li {{ margin: 0.22rem 0; }}
    code, .mono {{
      font-family: "Source Code Pro", ui-monospace, monospace;
      font-size: 0.84em;
    }}
    pre {{
      font-family: "Source Code Pro", monospace;
      font-size: 0.78rem;
      background: #f5f2ea;
      border: 1px solid #ddd;
      padding: 0.75rem 0.9rem;
      overflow-x: auto;
      line-height: 1.45;
    }}
    .eq {{
      display: block;
      text-align: center;
      margin: 0.9rem 0;
      font-style: italic;
    }}
    .eq-num {{ float: right; font-style: normal; font-family: "Source Sans 3", sans-serif; font-size: 0.85rem; }}
    .refs {{ font-size: 0.88rem; }}
    .refs p {{ text-align: left; padding-left: 1.5rem; text-indent: -1.5rem; margin: 0.35rem 0; }}
    footer.paper-foot {{
      margin-top: 2rem;
      padding-top: 0.75rem;
      border-top: 1px solid #ccc;
      font-family: "Source Sans 3", sans-serif;
      font-size: 0.75rem;
      color: var(--muted);
      text-align: center;
    }}
    @media print {{
      body {{ background: #fff; }}
      .page {{ box-shadow: none; border: none; margin: 0; max-width: none; }}
      ol.toc {{ columns: 1; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <p class="journal">Technical Report · Pipeline Systems Software · {PAPER_ID}</p>
    <h1 class="title">
      PipeFlow Nexus: An Integrated Digital Twin and Pipeline Lifecycle
      Management Workbench for Design, Hydraulics, and Operations
    </h1>
    <p class="authors">PipeFlow Nexus Engineering Team</p>
    <p class="affil">Software systems laboratory · pipeline digital twin research prototype</p>
    <p class="meta-line">
      Document ID {PAPER_ID} &nbsp;·&nbsp; Software version {VERSION} &nbsp;·&nbsp; {escape(date_long)}
      &nbsp;·&nbsp; Type: Research / technical paper (software system)
    </p>
    <hr class="rule"/>

    <div class="abstract">
      <span class="label">Abstract</span>
      <p style="margin:0;text-align:justify">
        Pipeline engineering and operations remain fragmented across computer-aided design (CAD),
        geographic information systems (GIS), spreadsheet hydraulics, supervisory control and data
        acquisition (SCADA), and document-centric reporting. This paper presents
        <strong>{PRODUCT}</strong>, an open research prototype that unifies route design,
        steady-state hydraulic analysis, materials recommendation, digital twin visualization,
        sensor ingest, and enterprise-style pipeline lifecycle management (PLM) outputs in a
        single web application. The system couples a Python FastAPI service layer with a
        React/TypeScript client, Leaflet and Cesium geospatial views, and a Darcy–Weisbach
        route solver augmented by optional Jeppson network solvers. We describe the problem
        setting, system architecture, algorithmic methods, end-to-end workflow, application
        programming interfaces (APIs), and an evaluation based on automated tests and a
        demonstrator corridor. Results indicate that the integrated path—from route geometry to
        hydraulic solve, PLM bundle, and industrial report—is operational for demonstration and
        research use, while several enterprise modules remain heuristic shells suitable for
        further industrial hardening.
      </p>
    </div>
    <p class="keywords">
      <strong>Keywords:</strong>
      digital twin; pipeline hydraulics; Darcy–Weisbach; PLM; GIS; FastAPI; React;
      SCADA ingest; materials selection; software architecture
    </p>

    <h2>Contents</h2>
    <ol class="toc">
      <li><a href="#sec1">Introduction</a></li>
      <li><a href="#sec2">Background and related work</a></li>
      <li><a href="#sec3">Problem statement and objectives</a></li>
      <li><a href="#sec4">System architecture</a></li>
      <li><a href="#sec5">Methodology and algorithms</a></li>
      <li><a href="#sec6">Implementation</a></li>
      <li><a href="#sec7">Workflow and case study path</a></li>
      <li><a href="#sec8">Evaluation</a></li>
      <li><a href="#sec9">Discussion and limitations</a></li>
      <li><a href="#sec10">Conclusion</a></li>
      <li><a href="#refs">References</a></li>
    </ol>

    <h2 id="sec1">1. Introduction</h2>
    <p>
      Energy and water transmission networks require coordinated decisions across geometry,
      fluid mechanics, materials, construction cost, and live operations. In practice these
      decisions are often made with disconnected tools, which increases latency between design
      intent and operational awareness. Digital twin research argues for a continuously
      synchronized cyber-physical representation of assets; meanwhile PLM systems emphasize
      structured engineering deliverables across the asset lifecycle.
    </p>
    <p>
      This paper contributes a concrete software system, {PRODUCT} (v{VERSION}), that
      operationalizes a research-oriented integration of (i) interactive GIS route design,
      (ii) physics-informed hydraulic analysis, (iii) rule-based materials and pipe sizing,
      (iv) a live twin with WebSocket updates, and (v) automated industrial and PLM reporting.
      The intent is not to replace certified engineering calculation packages, but to provide
      a reproducible, extensible platform for pipeline digital-twin experimentation and
      teaching-scale industrial demonstration.
    </p>

    <h2 id="sec2">2. Background and related work</h2>
    <p>
      Classical pipeline hydraulics textbooks and solvers (including Darcy–Weisbach friction
      formulations and network Hardy–Cross / nodal methods popularized in the Jeppson
      tradition) provide the numerical core for steady-state design checks [1,2]. GIS and CAD
      systems supply geometry but rarely close the loop to live telemetry. SCADA and historian
      stacks (MQTT, Modbus, OPC UA, time-series databases) supply operations data but seldom
      regenerate design reports. Prior digital-twin platforms emphasize semantic models and
      IoT connectivity; fewer public prototypes tightly couple route editing, friction-based
      head-loss marches, materials catalogs, and HTML engineering packs in one codebase.
    </p>
    <p>
      {PRODUCT} sits at this intersection: it borrows geospatial interaction patterns from
      web GIS, solver ideas from fluids libraries and Jeppson-style network decks, and
      presentation patterns from industrial reporting—while remaining deliberately modular so
      each algorithm can be replaced with higher-fidelity models.
    </p>

    <h2 id="sec3">3. Problem statement and objectives</h2>
    <h3>3.1 Industrial / research problem</h3>
    <p>
      Given a proposed or existing pipeline corridor, practitioners need rapid answers to:
      What is the elevation-driven static head? What friction losses arise at the design flow?
      Which material and diameter classes are plausible under pressure, temperature, budget,
      and service medium? How does live pressure telemetry relate to the same asset graph?
      How can engineering and business outputs be packaged for review?
    </p>
    <h3>3.2 Software objectives</h3>
    <ol>
      <li>Provide a unified interactive workbench for transmission, distribution, and household scales.</li>
      <li>Compute transparent, inspectable hydraulic results using established friction models.</li>
      <li>Expose twin state in real time for demonstration of leak/alarm scenarios.</li>
      <li>Emit structured PLM outputs and an industrial HTML report from the same project state.</li>
      <li>Remain installable as a research stack (Python package + SPA) with automated tests.</li>
    </ol>

    <h2 id="sec4">4. System architecture</h2>
    <p>
      Figure&nbsp;1 summarizes the logical architecture. A React single-page application (SPA)
      communicates with a FastAPI backend. Design state persists in a JSON project store.
      Optional MQTT/Modbus bridges and a sensor simulator feed the twin. Docker Compose can
      host Mosquitto, InfluxDB, and Grafana for an extended IoT lab.
    </p>

    <figure>
      <svg viewBox="0 0 760 280" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="System architecture">
        <rect x="20" y="20" width="200" height="240" fill="#eef2f7" stroke="#1a365d" stroke-width="1.5"/>
        <text x="120" y="42" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="13" font-weight="700" fill="#1a365d">Client (Vite :5173)</text>
        <rect x="40" y="58" width="160" height="36" fill="#fff" stroke="#555"/><text x="120" y="80" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">Enterprise UI / Sidebar</text>
        <rect x="40" y="104" width="160" height="36" fill="#fff" stroke="#555"/><text x="120" y="126" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">Leaflet Designer</text>
        <rect x="40" y="150" width="160" height="36" fill="#fff" stroke="#555"/><text x="120" y="172" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">Cesium Twin Globe</text>
        <rect x="40" y="196" width="160" height="36" fill="#fff" stroke="#555"/><text x="120" y="218" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">Reports / Modules</text>

        <path d="M220 140 H270" stroke="#333" stroke-width="1.5" marker-end="url(#arrow)"/>
        <text x="245" y="128" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="10">REST/WS</text>

        <rect x="270" y="20" width="250" height="240" fill="#f7f0e8" stroke="#1a365d" stroke-width="1.5"/>
        <text x="395" y="42" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="13" font-weight="700" fill="#1a365d">API (FastAPI :8000)</text>
        <rect x="290" y="58" width="210" height="28" fill="#fff" stroke="#555"/><text x="395" y="77" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">/design · analyze · report</text>
        <rect x="290" y="96" width="210" height="28" fill="#fff" stroke="#555"/><text x="395" y="115" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">/enterprise · PLM pack</text>
        <rect x="290" y="134" width="210" height="28" fill="#fff" stroke="#555"/><text x="395" y="153" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">/twin · /ws/twin · sensors</text>
        <rect x="290" y="172" width="210" height="28" fill="#fff" stroke="#555"/><text x="395" y="191" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">hydraulics · materials · GIS</text>
        <rect x="290" y="210" width="210" height="28" fill="#fff" stroke="#555"/><text x="395" y="229" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">project JSON store</text>

        <path d="M520 100 H560" stroke="#333" stroke-width="1.5" marker-end="url(#arrow)"/>
        <path d="M520 180 H560" stroke="#333" stroke-width="1.5" marker-end="url(#arrow)"/>

        <rect x="560" y="40" width="180" height="90" fill="#e8f0e9" stroke="#1a365d" stroke-width="1.5"/>
        <text x="650" y="62" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="12" font-weight="700" fill="#1a365d">Compute</text>
        <text x="650" y="84" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">Darcy · Jeppson</text>
        <text x="650" y="104" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">Elevation · sizing</text>

        <rect x="560" y="150" width="180" height="90" fill="#f0e8ef" stroke="#1a365d" stroke-width="1.5"/>
        <text x="650" y="172" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="12" font-weight="700" fill="#1a365d">IoT (optional)</text>
        <text x="650" y="194" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">MQTT · Modbus</text>
        <text x="650" y="214" text-anchor="middle" font-family="Source Sans 3,sans-serif" font-size="11">Influx · sim</text>

        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
            <path d="M0,0 L6,3 L0,6 Z" fill="#333"/>
          </marker>
        </defs>
      </svg>
      <figcaption>
        <strong>Figure 1.</strong> Logical architecture of {PRODUCT}: SPA client, FastAPI service
        layer, computational modules, and optional IoT stack.
      </figcaption>
    </figure>

    <h2 id="sec5">5. Methodology and algorithms</h2>
    <h3>5.1 Route geometry and elevation</h3>
    <p>
      Waypoints are densified along geodesic (haversine) segments. Elevation samples are
      requested from a public terrain API when available; otherwise a deterministic synthetic
      profile is generated so offline research remains reproducible.
    </p>
    <h3>5.2 Steady-state hydraulics (primary model)</h3>
    <p>
      For each pipe segment of length <em>L</em>, inner diameter <em>D</em>, mean velocity
      <em>V</em>, and Darcy friction factor <em>f</em>, frictional head loss follows
    </p>
    <p class="eq">
      h<sub>f</sub> = f (L/D) (V<sup>2</sup> / 2g)
      <span class="eq-num">(1)</span>
    </p>
    <p>
      The Reynolds number Re = VD/ν selects laminar or turbulent regimes; <em>f</em> is obtained
      from a fluids-library correlation (Colebrook–White class). Elevation change contributes
      static head. Pressures are marched from an upstream boundary along the route. This
      Darcy–Weisbach march is the <em>primary design truth</em> in the workbench. Hazen–Williams
      quantities may be shown as derived comparisons in the UI but are not the authoritative
      solver output.
    </p>
    <h3>5.3 Network solvers (optional)</h3>
    <p>
      For classical network decks, the platform can invoke Jeppson-style solvers (chapter
      families corresponding to single-pipe and network formulations) on <span class="mono">.inp</span>
      fixtures, enabling comparison against textbook networks [2].
    </p>
    <h3>5.4 Materials recommendation and pipe sizing</h3>
    <p>
      A curated catalog is filtered by fluid medium, pressure, temperature, design life, budget
      tier, and project scale. Candidates are scored by rule-based suitability. Diameter
      selection targets a service velocity band and maps to NPS / copper / plastic SDR tables.
    </p>
    <h3>5.5 Structural, cost, and AI heuristics</h3>
    <p>
      The PLM assembler estimates hoop-stress related wall checks (Barlow-type), CAPEX/OPEX
      proxies from length and bill-of-materials heuristics, and “AI” insights from pressure
      thresholds (leak probability, remaining useful life proxies). These are explicitly
      research/demo estimators rather than certified ML models.
    </p>
    <h3>5.6 Digital twin and alarms</h3>
    <p>
      An in-memory twin graph (junctions, segments, sensors) accepts HTTP/MQTT/Modbus readings.
      Low or negative pressures raise warning/critical alarms and are broadcast to WebSocket
      subscribers for live visualization.
    </p>

    <figure>
      <svg viewBox="0 0 760 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Analysis pipeline">
        <rect x="10" y="35" width="100" height="50" rx="2" fill="#1a365d"/><text x="60" y="65" text-anchor="middle" fill="#fff" font-family="Source Sans 3,sans-serif" font-size="12">Route</text>
        <text x="120" y="68" font-size="18">→</text>
        <rect x="140" y="35" width="100" height="50" rx="2" fill="#1a365d"/><text x="190" y="65" text-anchor="middle" fill="#fff" font-family="Source Sans 3,sans-serif" font-size="12">Elevation</text>
        <text x="250" y="68" font-size="18">→</text>
        <rect x="270" y="35" width="100" height="50" rx="2" fill="#1a365d"/><text x="320" y="65" text-anchor="middle" fill="#fff" font-family="Source Sans 3,sans-serif" font-size="12">Materials</text>
        <text x="380" y="68" font-size="18">→</text>
        <rect x="400" y="35" width="100" height="50" rx="2" fill="#1a365d"/><text x="450" y="65" text-anchor="middle" fill="#fff" font-family="Source Sans 3,sans-serif" font-size="12">Sizing</text>
        <text x="510" y="68" font-size="18">→</text>
        <rect x="530" y="35" width="100" height="50" rx="2" fill="#1a365d"/><text x="580" y="65" text-anchor="middle" fill="#fff" font-family="Source Sans 3,sans-serif" font-size="12">Darcy</text>
        <text x="640" y="68" font-size="18">→</text>
        <rect x="660" y="35" width="90" height="50" rx="2" fill="#1a365d"/><text x="705" y="65" text-anchor="middle" fill="#fff" font-family="Source Sans 3,sans-serif" font-size="12">Report</text>
      </svg>
      <figcaption>
        <strong>Figure 2.</strong> Design-time analysis pipeline executed by
        <span class="mono">POST /design/projects/{{id}}/analyze</span>.
      </figcaption>
    </figure>

    <h2 id="sec6">6. Implementation</h2>
    <h3>6.1 Languages and stack</h3>
    <table>
      <caption><strong>Table 1.</strong> Technology stack used in the research prototype.</caption>
      <thead><tr><th>Layer</th><th>Technologies</th></tr></thead>
      <tbody>
        <tr><td>Backend</td><td>Python ≥3.10, FastAPI, Pydantic v2, Uvicorn</td></tr>
        <tr><td>Frontend</td><td>TypeScript, React 19, Vite 8, CSS</td></tr>
        <tr><td>Geospatial / 3D</td><td>Leaflet, react-leaflet, Cesium</td></tr>
        <tr><td>Numerics</td><td>fluids, NumPy, SciPy; optional jeppson-python</td></tr>
        <tr><td>GIS I/O</td><td>GeoJSON, KML, DXF (ezdxf), httpx elevation</td></tr>
        <tr><td>IoT</td><td>paho-mqtt, pymodbus, InfluxDB client</td></tr>
      </tbody>
    </table>
    <h3>6.2 Package layout</h3>
    <p>
      Domain packages live under <span class="mono">src/pipeflow_nexus/</span>
      (<span class="mono">design</span>, <span class="mono">gis</span>,
      <span class="mono">hydraulics</span>, <span class="mono">materials</span>,
      <span class="mono">enterprise</span>, <span class="mono">reporting</span>,
      <span class="mono">twin</span>, <span class="mono">ingest</span>,
      <span class="mono">scada</span>). The SPA resides in <span class="mono">frontend/</span>.
      Console scripts <span class="mono">pipeflow-api</span>,
      <span class="mono">pipeflow-mqtt</span>, and <span class="mono">pipeflow-modbus</span>
      are declared in <span class="mono">pyproject.toml</span>.
    </p>
    <h3>6.3 Notable APIs</h3>
    <ul>
      <li><span class="mono">/design/projects/*</span> — CRUD, route, import, elevation, analyze, industrial report</li>
      <li><span class="mono">/enterprise/projects/{{id}}/plm-outputs</span> — twenty-section PLM bundle + KPI cards</li>
      <li><span class="mono">/twin</span>, <span class="mono">/ws/twin</span>, <span class="mono">/sensors/reading</span> — twin &amp; ingest</li>
      <li><span class="mono">/docs/software-report</span> — this research paper (HTML)</li>
    </ul>

    <h2 id="sec7">7. Workflow and case study path</h2>
    <p>
      A canonical user study path proceeds as follows. (1)&nbsp;Create a project at transmission,
      distribution, or household scale. (2)&nbsp;Author a route on the Leaflet map or import
      GeoJSON/KML/DXF. (3)&nbsp;Specify fluid medium, flow, pressure, temperature, lifetime, and
      budget. (4)&nbsp;Invoke Analyze to run Figure&nbsp;2. (5)&nbsp;Inspect Results and enterprise
      KPIs. (6)&nbsp;Observe the Gulf Coast demonstrator twin under sensor simulation
      (normal or induced leak). (7)&nbsp;Export the industrial engineering HTML report for the
      <em>pipeline project</em>; separately, open this technical paper for the <em>software system</em>.
    </p>

    <h2 id="sec8">8. Evaluation</h2>
    <h3>8.1 Automated verification</h3>
    <p>
      Correctness of the software spine is assessed with pytest integration tests covering GIS
      import, material rules, pipe sizing, Darcy route analysis, industrial report generation,
      enterprise PLM shape (section cardinality and dashboard cards), twin alarm behaviour, and
      optional Jeppson solves. Tests run under
      <span class="mono">PIPEFLOW_EPHEMERAL=1</span> for isolated stores.
    </p>
    <table>
      <caption><strong>Table 2.</strong> Evaluation dimensions for the research prototype.</caption>
      <thead><tr><th>Dimension</th><th>Evidence</th><th>Outcome (prototype)</th></tr></thead>
      <tbody>
        <tr><td>Design closed loop</td><td>API create → route → analyze → report</td><td>Pass in automated suite</td></tr>
        <tr><td>Hydraulic transparency</td><td>Per-segment Re, f, head loss exposed</td><td>Inspectable in UI/report</td></tr>
        <tr><td>Twin latency path</td><td>Sensor POST → alarm → WebSocket</td><td>Demonstrated live</td></tr>
        <tr><td>PLM completeness</td><td>20 sections + 12 KPI cards</td><td>Schema-checked in tests</td></tr>
        <tr><td>Enterprise breadth</td><td>23 nav domains</td><td>UI live; backend depth varies</td></tr>
      </tbody>
    </table>
    <h3>8.2 Demonstrator</h3>
    <p>
      A Gulf Coast–style corridor (Baytown → Beaumont approximation) seeds both a design project
      and the default twin network, providing a reproducible narrative for demos and teaching.
    </p>

    <h2 id="sec9">9. Discussion and limitations</h2>
    <p>
      Strengths of the present work include tight integration of geometry, Darcy analysis,
      materials, twin, and reporting; a clear separation between industrial project reports and
      software documentation; and a stack that is easy to run locally for research. Limitations
      are equally important to state for scientific honesty: AI modules are threshold heuristics;
      many SCADA protocol entries are interface shells; collaboration/security features use
      browser local storage; multiphase and surge physics are not full transient simulators;
      and outputs are not PE-stamped deliverables. Future work includes higher-fidelity transient
      hydraulics, trained anomaly models, OPC UA adapters, PDF/regulatory export, and multi-user
      persistence with audit trails.
    </p>

    <h2 id="sec10">10. Conclusion</h2>
    <p>
      We presented {PRODUCT}, a research prototype that frames pipeline digital twin and PLM
      capabilities as a single software system. The paper detailed the motivating problem,
      architecture, Darcy-centred methodology, implementation stack, workflow, and evaluation
      evidence. The system demonstrates that an academically transparent, test-backed workbench
      can connect design-time hydraulics with operations-time twin views—providing a foundation
      for further industrial and scientific extension.
    </p>

    <h2 id="refs">References</h2>
    <div class="refs">
      <p>[1] Crane Co., <em>Flow of Fluids Through Valves, Fittings, and Pipe</em>, Technical Paper No. 410 (TP-410), various editions. Darcy–Weisbach practice reference.</p>
      <p>[2] R. W. Jeppson, <em>Analysis of Flow in Pipe Networks</em>, Ann Arbor Science, 1976 (and related teaching solver traditions).</p>
      <p>[3] C. F. Colebrook, “Turbulent flow in pipes, with particular reference to the transition region between the smooth and rough pipe laws,” <em>J. Inst. Civil Engineers</em>, 1939.</p>
      <p>[4] ASME B31.4 / B31.8 (representative), pipeline transportation systems for liquids and gas—design code families referenced by compliance heuristics.</p>
      <p>[5] API / ISO / NACE recommended practices (representative), materials, corrosion, and integrity themes used as checklist targets in the PLM compliance module.</p>
      <p>[6] FastAPI / Pydantic documentation; React and Vite documentation — implementation platforms for the presented service and SPA.</p>
      <p>[7] CesiumJS and Leaflet project documentation — interactive globe and map rendering used in the twin and designer views.</p>
      <p>[8] MQTT (OASIS) and Modbus application protocol specifications — optional SCADA ingest bridges in the prototype.</p>
      <p>[9] {PRODUCT} software repository, version {VERSION}, technical report {PAPER_ID}, generated {escape(date_iso)}.</p>
    </div>

    <h2>Appendix A. How to reproduce the software environment</h2>
    <pre>{escape('''cd pipeflow-nexus
source .venv/bin/activate
pip install -e ".[hydraulics,dev]"
pipeflow-api                          # http://127.0.0.1:8000
cd frontend && npm install && npm run dev   # http://127.0.0.1:5173
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest tests/ -q
# This paper:  GET /docs/software-report
# Markdown:    GET /docs/software-report?format=markdown''')}</pre>

    <h2>Appendix B. Distinction of report types</h2>
    <table>
      <caption><strong>Table 3.</strong> Report typology in {PRODUCT}.</caption>
      <thead><tr><th>Report</th><th>Subject</th><th>Typical contents</th></tr></thead>
      <tbody>
        <tr><td>Industrial engineering report</td><td>A pipeline <em>project</em></td><td>Need, hydraulics, cost, graphs, compliance</td></tr>
        <tr><td>This technical paper</td><td>The <em>software system</em></td><td>Abstract, methods, algorithms, evaluation, references</td></tr>
      </tbody>
    </table>

    <footer class="paper-foot">
      {PAPER_ID} · {PRODUCT} v{VERSION} · Research / technical paper · {escape(date_long)} ·
      Not a peer-reviewed journal publication; formatted for research-style presentation.
    </footer>
  </div>
</body>
</html>
"""


def build_software_report_markdown() -> str:
    now = datetime.now(timezone.utc).isoformat()
    return f"""# PipeFlow Nexus: An Integrated Digital Twin and Pipeline Lifecycle Management Workbench

**Technical Report** {PAPER_ID} · Software v{VERSION} · Generated {now}

## Abstract

Pipeline engineering and operations remain fragmented across CAD, GIS, spreadsheet hydraulics,
SCADA, and document reporting. This paper presents **PipeFlow Nexus**, a research prototype that
unifies route design, Darcy–Weisbach hydraulic analysis, materials recommendation, digital twin
visualization, sensor ingest, and PLM outputs in one web application (Python FastAPI + React/TypeScript).
We describe problem, architecture, algorithms, implementation, workflow, evaluation, and limitations.

**Keywords:** digital twin; pipeline hydraulics; Darcy–Weisbach; PLM; GIS; FastAPI; React; SCADA

## 1. Introduction

This work contributes an integrated software system for pipeline digital-twin experimentation:
interactive GIS design, physics-informed hydraulics, materials sizing, live twin, and automated reporting.

## 2. Background and related work

Classical Darcy–Weisbach and Jeppson-style network methods; web GIS; SCADA ingest; digital twin platforms.

## 3. Problem statement and objectives

Unify design-time and operations-time views; expose transparent hydraulics; emit PLM/industrial reports;
remain reproducible for research.

## 4. System architecture

SPA (:5173) → FastAPI (:8000) → design / enterprise / twin / hydraulics / materials; optional MQTT/Modbus/Influx.

## 5. Methodology and algorithms

Elevation sampling; Darcy head loss (1) as primary truth; optional Jeppson; materials scoring; pipe tables;
Barlow/cost/AI heuristics; twin alarms.

## 6. Implementation

Python FastAPI, React, Leaflet, Cesium, fluids/SciPy; packages under `src/pipeflow_nexus/`.

## 7. Workflow

Create → route → fluid duty → analyze → twin/ops → industrial report (project) / this paper (software).

## 8. Evaluation

Pytest spine (design, enterprise PLM shape, twin alarms); Gulf Coast demonstrator.

## 9. Discussion and limitations

Heuristic AI; partial SCADA shells; not PE-stamped; future transient/ML/OPC UA work.

## 10. Conclusion

PipeFlow Nexus demonstrates a transparent, test-backed workbench linking design hydraulics and twin ops.

## References

[1] Crane TP-410. [2] Jeppson (1976). [3] Colebrook (1939). [4] ASME B31.x. [5] API/ISO/NACE.
[6] FastAPI/React/Vite. [7] Cesium/Leaflet. [8] MQTT/Modbus. [9] This repository v{VERSION}.

Open HTML: `GET /docs/software-report`
"""


def ensure_software_report_pdf() -> Path | None:
    """Write (or reuse) a PDF of the research paper via headless Chrome.

    Returns the PDF path, or None if Chrome is unavailable and no cached PDF exists.
    """
    import shutil
    import subprocess
    import tempfile

    repo_docs = Path(__file__).resolve().parents[3] / "docs"
    repo_docs.mkdir(parents=True, exist_ok=True)
    pdf_path = repo_docs / "PipeFlow-Nexus-Software-Research-Paper.pdf"

    chrome = (
        shutil.which("google-chrome-stable")
        or shutil.which("google-chrome")
        or shutil.which("chromium-browser")
        or shutil.which("chromium")
    )
    if chrome:
        html = build_software_report_html()
        with tempfile.TemporaryDirectory() as tmp:
            html_path = Path(tmp) / "paper.html"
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
                    timeout=60,
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
                if pdf_path.is_file():
                    return pdf_path
                return None
        if pdf_path.is_file():
            return pdf_path

    return pdf_path if pdf_path.is_file() else None
