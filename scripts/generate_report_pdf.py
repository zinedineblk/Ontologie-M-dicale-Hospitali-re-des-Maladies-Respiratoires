"""
Generates a polished academic A4 PDF report `Rapport_Projet_RCR.pdf` directly
from live ontology metrics, SPARQL query results, the 10-case evaluation benchmark,
existing figures in `docs/figures/`, and assets/screenshots in `docs/assets/`.

Uses headless Microsoft Edge or Google Chrome (`--print-to-pdf`), requiring no
LaTeX or LibreOffice installation.
"""

from __future__ import annotations

import html
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.evaluate_system import evaluate
from src.ontology_manager import OntologyManager
from src.sparql_queries import PRESET_SPARQL_QUERIES

FIG_DIR = ROOT_DIR / "docs" / "figures"
ASSET_DIR = ROOT_DIR / "docs" / "assets"
OUT_HTML = ROOT_DIR / "docs" / "rapport_rcr_printable.html"
OUT_PDF = ROOT_DIR / "Rapport_Projet_RCR.pdf"


def find_browser() -> Path:
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("Aucun navigateur compatible (Edge ou Chrome) trouvé pour l'export PDF.")


def file_uri(path: Path) -> str:
    return path.resolve().as_uri()


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def render_figure_block(path: Path, caption: str, max_height_mm: int = 105) -> str:
    if not path.exists():
        return ""
    return f"""
    <figure class="report-figure">
      <img src="{file_uri(path)}" alt="{esc(caption)}" style="max-height:{max_height_mm}mm;" />
      <figcaption>{esc(caption)}</figcaption>
    </figure>
    """


def build_html(om: OntologyManager, metrics: dict, summary: dict) -> str:
    logo_path = ASSET_DIR / "univ2.jpg"
    logo_html = (
        f'<img class="univ-logo" src="{file_uri(logo_path)}" alt="Logo Université Abderrahmane Mira" />'
        if logo_path.exists()
        else ""
    )

    sparql_rows_html = []
    for i, q in enumerate(PRESET_SPARQL_QUERIES, 1):
        cnt = om.execute_sparql(q["query"])["count"]
        title = q["title"].split(". ", 1)[-1]
        sparql_rows_html.append(
            f"<tr>"
            f"<td class='mono center'><strong>Q{i}</strong></td>"
            f"<td><strong>{esc(title)}</strong><div class='cell-sub'>{esc(q['description'])}</div></td>"
            f"<td class='center'><span class='badge badge-teal'>{cnt}</span></td>"
            f"</tr>"
        )

    eval_rows_html = []
    for r in summary["details"]:
        triage_cls = "badge-danger" if r["triage"] == "URGENT" else ("badge-warn" if r["triage"] == "MODÉRÉ" else "badge-ok")
        blocked = ", ".join(r["blocked"]) if r["blocked"] else "—"
        blocked_html = f"<span class='badge badge-danger'>{esc(blocked)}</span>" if r["blocked"] else "<span class='muted'>—</span>"
        eval_rows_html.append(
            f"<tr>"
            f"<td class='mono'><strong>{esc(r['case_id'])}</strong></td>"
            f"<td>{esc(r['patient'])}</td>"
            f"<td class='mono small'>{esc(r['expected'])}</td>"
            f"<td class='mono small'>{esc(r['predicted_top1'])}</td>"
            f"<td class='center'><strong>{r['confidence']}%</strong></td>"
            f"<td class='center'><span class='badge {triage_cls}'>{esc(r['triage'])}</span></td>"
            f"<td class='center'>{blocked_html}</td>"
            f"</tr>"
        )

    tbox_rows = [
        ("Maladies", ":Disease", "19", "AcuteNasopharyngitis (82272006), CommunityAcquiredPneumonia (385093006), BronchialAsthma (195967001), COPD (13645005), COVID19 (1119302008)"),
        ("Symptômes", ":Symptom", "23", "Cough (49727002), Dyspnea (267036007), Fever (386661006), SoreThroat (162388002), Anosmia (44169009)"),
        ("Médicaments", ":Medication", "19", "Amoxicillin (372687004), Azithromycin (387531004), Salbutamol (372895004), Paracetamol (387517004), Oseltamivir (777006006)"),
        ("Organes", ":AnatomicalStructure", "16", "UpperRespiratoryTract (40240009), Lungs (39607008), Bronchi (955009), Alveoli (361364000), Nasopharynx (71836000)"),
        ("Pathogènes", ":Pathogen", "12", "Rhinovirus (71248009), InfluenzaVirus (407479009), SARS_CoV_2 (840533007), StreptococcusPneumoniae (9861002)"),
        ("Facteurs de risque", ":RiskFactor", "11", "Smoking (77176002), PenicillinAllergy (91936005), Childhood, ElderlyAge, WeakenedImmuneSystem"),
        ("Dossiers patients", ":Patient", "5", "Patient, UrgentTriagePatient, SuspectedBacterialPatient, SuspectedViralUpperPatient, SuspectedAsthmaPatient"),
    ]
    tbox_rows_html = "\n".join(
        f"<tr><td><strong>{esc(a)}</strong></td><td class='mono'>{esc(b)}</td><td class='center'><span class='badge badge-owl'>{esc(c)}</span></td><td class='small'>{esc(d)}</td></tr>"
        for a, b, c, d in tbox_rows
    )

    protege_fig = render_figure_block(
        ASSET_DIR / "protege_classes.jpg",
        "Figure 1 : Hiérarchie assertee des classes dans Protégé Desktop (Disease, Medication, Pathogen).",
        max_height_mm=65,
    )
    protege_reasoner_fig = render_figure_block(
        ASSET_DIR / "protege_reasoner_log.jpg",
        "Figure 2 : Raisonneur actif (Reasoner active), classification inférée et journal Protégé sans erreur.",
        max_height_mm=65,
    )
    ui_diag = render_figure_block(
        ASSET_DIR / "ui_diag.png",
        "Figure 3 : Interface MediOnto RCR — Onglet Diagnostic & Triage (constantes vitales, symptômes, score et trace).",
        max_height_mm=64,
    )
    ui_graph = render_figure_block(
        ASSET_DIR / "ui_graph.png",
        "Figure 4 : Explorateur interactif de graphe ontologique (zoom, filtrage par catégorie et inspection SNOMED CT).",
        max_height_mm=64,
    )
    ui_sparql = render_figure_block(
        ASSET_DIR / "ui_sparql.png",
        "Figure 5 : Console SPARQL 1.1 avec exécution temps réel, filtrage et export CSV.",
        max_height_mm=86,
    )
    ui_metrics = render_figure_block(
        ASSET_DIR / "ui_metrics.png",
        "Figure 6 : Tableau de bord Métriques & Cohorte Hospitalière (indicateurs TBox/ABox et cohorte patients).",
        max_height_mm=86,
    )

    fig1 = render_figure_block(
        FIG_DIR / "fig1_ontology_metrics_sparql.png",
        "Figure 7 : Répartition des 105 classes OWL par axe SNOMED CT et volume de résultats des 11 requêtes SPARQL.",
        max_height_mm=62,
    )
    fig2 = render_figure_block(
        FIG_DIR / "fig2_knowledge_graph_subgraph.png",
        "Figure 8 : Sous-graphe sémantique OWL (Pneumonie aiguë communautaire & Asthme bronchique).",
        max_height_mm=96,
    )
    fig3 = render_figure_block(
        FIG_DIR / "fig3_mereology_partof.png",
        "Figure 9 : Méréologie anatomique transitive (partOf) et propagation affects ∘ partOf ⊑ affects.",
        max_height_mm=88,
    )
    fig4 = render_figure_block(
        FIG_DIR / "fig4_diagnostic_evaluation.png",
        "Figure 10 : Scores de confiance sémantique et niveaux de triage sur la cohorte synthétique de test (10 cas).",
        max_height_mm=60,
    )

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <title>Rapport Projet RCR — MediOnto RCR</title>
  <style>
    :root {{
      --text: #111111;
      --text-soft: #222222;
      --muted: #555555;
      --border: #cccccc;
      --border-dark: #222222;
      --surface-alt: #f5f5f5;
    }}

    @page {{
      size: A4;
      margin: 18mm 17mm 18mm 17mm;
      @top-left {{
        content: "MediOnto RCR — Ontologie Médicale Respiratoire";
        font-family: Calibri, 'Segoe UI', Arial, sans-serif;
        font-size: 8pt;
        color: #555555;
        border-bottom: 0.5pt solid #bbbbbb;
        padding-bottom: 3px;
        margin-bottom: 6px;
        white-space: nowrap;
      }}
      @top-center {{
        content: "";
        border-bottom: 0.5pt solid #bbbbbb;
        padding-bottom: 3px;
        margin-bottom: 6px;
      }}
      @top-right {{
        content: "Master 1 IA · RCR";
        font-family: Calibri, 'Segoe UI', Arial, sans-serif;
        font-size: 8pt;
        color: #555555;
        border-bottom: 0.5pt solid #bbbbbb;
        padding-bottom: 3px;
        margin-bottom: 6px;
        white-space: nowrap;
      }}
      @bottom-left {{
        content: "Université Abderrahmane Mira — Béjaïa · 2026 / 2027";
        font-family: Calibri, 'Segoe UI', Arial, sans-serif;
        font-size: 8pt;
        color: #555555;
        border-top: 0.5pt solid #bbbbbb;
        padding-top: 3px;
        white-space: nowrap;
      }}
      @bottom-center {{
        content: "";
        border-top: 0.5pt solid #bbbbbb;
        padding-top: 3px;
      }}
      @bottom-right {{
        content: "Page " counter(page) " / " counter(pages);
        font-family: Calibri, 'Segoe UI', Arial, sans-serif;
        font-size: 8pt;
        color: #111111;
        border-top: 0.5pt solid #bbbbbb;
        padding-top: 3px;
        white-space: nowrap;
      }}
    }}

    @page :first {{
      margin: 0;
      @top-left {{ content: none; }}
      @top-center {{ content: none; }}
      @top-right {{ content: none; }}
      @bottom-left {{ content: none; }}
      @bottom-center {{ content: none; }}
      @bottom-right {{ content: none; }}
    }}

    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: Calibri, 'Segoe UI', Arial, sans-serif;
      font-size: 10pt;
      line-height: 1.5;
      color: var(--text);
      background: #ffffff;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}

    /* COVER PAGE */
    .cover {{
      width: 210mm;
      height: 297mm;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      padding: 20mm 20mm 18mm 20mm;
      background: #ffffff;
      page-break-after: always;
    }}

    .cover-univ {{
      display: flex;
      align-items: center;
      gap: 16px;
      padding-bottom: 6mm;
      border-bottom: 1pt solid var(--border-dark);
    }}
    .univ-logo {{
      width: 72px;
      height: 72px;
      object-fit: cover;
      border: 0.75pt solid #999999;
      flex-shrink: 0;
    }}
    .univ-text {{
      flex: 1;
      text-align: center;
      padding-right: 12px;
    }}
    .univ-rep {{
      font-size: 8.5pt;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text);
      font-weight: 700;
    }}
    .univ-min {{
      font-size: 8.2pt;
      color: var(--muted);
      margin-bottom: 4px;
    }}
    .univ-name {{
      font-size: 13pt;
      font-weight: 700;
      color: var(--text);
    }}
    .univ-fac {{
      font-size: 9.5pt;
      color: var(--text-soft);
      margin-top: 2px;
    }}

    .cover-center {{
      margin: auto 0;
      text-align: center;
      padding: 10mm 0;
    }}
    .cover-pill {{
      font-size: 10pt;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--text);
      margin-bottom: 4mm;
    }}
    .cover-module {{
      font-size: 10pt;
      color: var(--muted);
      margin-bottom: 12mm;
    }}
    .cover-title {{
      font-size: 22pt;
      font-weight: 700;
      line-height: 1.25;
      color: var(--text);
      margin-bottom: 6mm;
    }}
    .cover-title-rule {{
      width: 55mm;
      height: 1pt;
      margin: 0 auto 7mm auto;
      background: var(--border-dark);
    }}
    .cover-subtitle {{
      font-size: 10.5pt;
      color: var(--text-soft);
      max-width: 148mm;
      margin: 0 auto;
      line-height: 1.5;
    }}

    .cover-bottom {{
      margin-top: 8mm;
    }}
    .authors-box {{
      border-top: 1pt solid var(--border);
      border-bottom: 1pt solid var(--border);
      padding: 12px 4px;
      margin-bottom: 12px;
    }}
    .authors-label {{
      font-size: 8.5pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text);
      margin-bottom: 8px;
    }}
    .authors-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 6px 20px;
    }}
    .author-item {{
      font-size: 10.5pt;
      font-weight: 600;
      color: var(--text);
    }}

    .cover-meta {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-top: 6px;
      font-size: 9pt;
      color: var(--text-soft);
    }}

    /* CONTENT TYPOGRAPHY */
    h1.chapter {{
      font-size: 14pt;
      font-weight: 700;
      color: var(--text);
      border-bottom: 1pt solid var(--border-dark);
      padding-bottom: 3px;
      margin: 0 0 10px 0;
    }}
    h1.chapter .ch-num {{
      margin-right: 5px;
    }}
    h2.section {{
      font-size: 11.2pt;
      font-weight: 700;
      color: var(--text);
      margin: 12px 0 5px 0;
      page-break-after: avoid;
    }}
    h3.sub {{
      font-size: 9.8pt;
      font-weight: 700;
      color: var(--text);
      margin: 9px 0 4px 0;
      page-break-after: avoid;
    }}
    p {{
      margin-bottom: 6px;
      text-align: justify;
      color: var(--text-soft);
    }}
    ul, ol {{
      margin: 3px 0 7px 18px;
      color: var(--text-soft);
    }}
    li {{ margin-bottom: 2.5px; }}
    code {{
      font-family: Consolas, 'Courier New', monospace;
      font-size: 8.5pt;
      background: #f3f3f3;
      color: #111111;
      padding: 0.5px 3px;
      border-radius: 2px;
    }}
    .mono {{ font-family: Consolas, 'Courier New', monospace; font-size: 8pt; }}
    .small {{ font-size: 7.8pt; }}
    .center {{ text-align: center; }}
    .muted {{ color: var(--muted); }}
    .page-break {{ page-break-before: always; }}

    /* BOXES & CALLOUTS */
    .callout {{
      background: #fafafa;
      border: 0.75pt solid #bbbbbb;
      border-left: 2.5pt solid #222222;
      padding: 9px 12px;
      margin: 10px 0;
      font-size: 9pt;
      page-break-inside: avoid;
    }}
    .callout.warn {{
      background: #fafafa;
      border-color: #bbbbbb;
      border-left-color: #222222;
    }}
    .callout-title {{
      font-weight: 700;
      color: var(--text);
      margin-bottom: 3px;
      font-size: 9pt;
    }}

    .formula-box {{
      background: #fafafa;
      border: 0.75pt solid var(--border);
      padding: 8px 14px;
      margin: 8px 0;
      text-align: center;
      font-family: 'Cambria Math', Georgia, serif;
      font-size: 10.5pt;
      color: var(--text);
      page-break-inside: avoid;
    }}

    .axiom-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 4px;
      background: #fafafa;
      border: 0.75pt solid var(--border);
      padding: 9px 12px;
      margin: 8px 0;
      font-size: 8.6pt;
      page-break-inside: avoid;
    }}
    .axiom-grid div strong {{ color: var(--text); font-family: Consolas, monospace; font-size: 8.2pt; }}

    /* TOC */
    .toc {{
      border-top: 0.75pt solid var(--border);
      border-bottom: 0.75pt solid var(--border);
      padding: 8px 2px;
      margin-top: 6px;
    }}
    .toc-row {{
      display: flex;
      justify-content: space-between;
      padding: 2.5px 0;
      border-bottom: 0.5pt dotted #dddddd;
      font-size: 8.8pt;
    }}
    .toc-row:last-child {{ border-bottom: none; }}
    .toc-row.major {{ font-weight: 700; color: var(--text); margin-top: 2px; }}
    .toc-row.minor {{ padding-left: 16px; color: var(--text-soft); font-size: 8.3pt; }}

    /* TABLES */
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 6px 0 9px 0;
      font-size: 8.2pt;
      page-break-inside: avoid;
    }}
    th {{
      background: #ededed;
      color: #111111;
      font-weight: 700;
      padding: 5.5px 7px;
      text-align: left;
      font-size: 8pt;
      border: 0.6pt solid #999999;
    }}
    td {{
      padding: 4.5px 7px;
      border: 0.6pt solid #cccccc;
      vertical-align: top;
      color: var(--text-soft);
    }}
    tr:nth-child(even) td {{ background: #fafafa; }}
    .cell-sub {{ font-size: 7.4pt; color: var(--muted); margin-top: 1px; }}

    /* BADGES (monochrome) */
    .badge {{
      display: inline-block;
      padding: 1px 5px;
      border: 0.5pt solid #999999;
      background: #ffffff;
      color: #111111;
      font-size: 7.3pt;
      font-weight: 700;
      white-space: nowrap;
    }}

    /* KPI ROW (simple monochrome table strip) */
    .kpi-row {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      margin: 8px 0 11px 0;
      border: 0.75pt solid #999999;
      page-break-inside: avoid;
    }}
    .kpi-box {{
      border-right: 0.75pt solid #cccccc;
      padding: 7px 8px;
      text-align: center;
      background: #ffffff;
    }}
    .kpi-box:last-child {{ border-right: none; }}
    .kpi-box .kval {{ font-size: 13pt; font-weight: 700; color: var(--text); line-height: 1.15; }}
    .kpi-box .klbl {{ font-size: 7.4pt; color: var(--muted); margin-top: 2px; }}

    /* FIGURES */
    .report-figure {{
      margin: 7px 0 9px 0;
      text-align: center;
      page-break-inside: avoid;
    }}
    .figure-row-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      align-items: start;
      page-break-inside: avoid;
    }}
    .figure-row-2 .report-figure {{ margin: 4px 0 6px 0; }}
    .report-figure img {{
      max-width: 100%;
      width: auto;
      height: auto;
      border: 0.6pt solid #bbbbbb;
      padding: 2px;
      background: #ffffff;
    }}
    .report-figure figcaption {{
      margin-top: 4px;
      font-size: 8.2pt;
      font-style: italic;
      color: var(--muted);
    }}

    /* BIBLIOGRAPHY */
    .bib-list {{
      list-style: none;
      margin: 4px 0 0 0;
      padding: 0;
    }}
    .bib-list li {{
      display: flex;
      gap: 8px;
      font-size: 8pt;
      line-height: 1.35;
      margin-bottom: 3px;
      text-align: left;
      color: var(--text-soft);
    }}
    .bib-ref {{
      font-weight: 700;
      color: var(--text);
      font-family: Consolas, monospace;
      font-size: 8pt;
      min-width: 26px;
    }}
    .bib-list a {{ color: var(--text); text-decoration: underline; }}
  </style>
</head>
<body>

  <!-- ======================= PAGE DE GARDE ======================= -->
  <section class="cover">
    <div class="cover-univ">
      {logo_html}
      <div class="univ-text">
        <div class="univ-rep">République Algérienne Démocratique et Populaire</div>
        <div class="univ-min">Ministère de l'Enseignement Supérieur et de la Recherche Scientifique</div>
        <div class="univ-name">Université Abderrahmane Mira — Béjaïa</div>
        <div class="univ-fac">Faculté des Sciences Exactes · Département d'Informatique</div>
      </div>
    </div>

    <div class="cover-center">
      <div class="cover-pill">Master 1 — Intelligence Artificielle</div>
      <div class="cover-module">Module : Représentation des Connaissances et Raisonnement (RCR)</div>
      <h1 class="cover-title">
        Ontologie Médicale Hospitalière<br/>des Maladies Respiratoires
      </h1>
      <div class="cover-title-rule"></div>
      <p class="cover-subtitle">
        Modélisation formelle en <strong>OWL 2 DL</strong> inspirée de <strong>SNOMED CT</strong>, raisonnement
        méréologique et sémantique, requêtage <strong>SPARQL 1.1</strong> et application web interactive
        d'aide au diagnostic clinique (<strong>MediOnto RCR</strong>).
      </p>
    </div>

    <div class="cover-bottom">
      <div class="authors-box">
        <div class="authors-label">Réalisé par :</div>
        <div class="authors-grid">
          <div class="author-item">• Bellik Zineddine</div>
          <div class="author-item">• Aftis Aissa</div>
          <div class="author-item">• Chekkal Boualem</div>
          <div class="author-item">• Bouchama Mohamed</div>
        </div>
      </div>

      <div class="cover-meta">
        <span>Année universitaire : <strong>2026 / 2027</strong></span>
        <span>Date de remise : <strong>24 Décembre 2026</strong></span>
      </div>
    </div>
  </section>

  <!-- ======================= RÉSUMÉ & SOMMAIRE ======================= -->
  <section>
    <h1 class="chapter">Résumé exécutif</h1>
    <p>
      Ce rapport présente la conception, l'implémentation et l'évaluation d'une ontologie médicale hospitalière en
      <strong>OWL 2 DL</strong> dédiée aux pathologies respiratoires (<code>RespiratoryDiseases.owl</code>), inspirée
      des principes hiérarchiques et méréologiques de <strong>SNOMED CT</strong>, ainsi que de l'application web
      interactive d'aide au diagnostic clinique <strong>MediOnto RCR</strong>.
    </p>
    <p>
      À partir d'un noyau initial centré sur la rhinopharyngite aiguë (26 classes et 4 propriétés), l'ontologie a été
      étendue à <strong>{metrics['total_classes']} classes OWL</strong>, <strong>{metrics['total_object_properties']}
      propriétés objet</strong>, <strong>{metrics['total_data_properties']} propriétés de données</strong>,
      <strong>{metrics['total_annotation_properties']} propriétés d'annotation</strong> (<code>snomedCode</code>,
      <code>icd10Code</code>, <code>clinicalGuideline</code>), <strong>{metrics['total_individuals']} individus
      (ABox)</strong> et <strong>{metrics['total_triples']} triplets RDF</strong>, dont
      <strong>{metrics['snomed_mapped_concepts']} concepts alignés sur des identifiants SNOMED CT</strong>.
    </p>
    <p>
      Le prototype logiciel associe : (1) un moteur de raisonnement sémantique exploitant la subsomption taxonomique,
      la méréologie transitive (<code>partOf+</code>), la chaîne de propriétés <code>affects ∘ partOf ⊑ affects</code>,
      les classes définies (<code>owl:equivalentClass</code>) et le contrôle des contre-indications médicamenteuses ;
      (2) une interface Web moderne et entièrement hors ligne intégrant un module de triage, un explorateur de graphe
      interactif, une console <strong>SPARQL 1.1</strong> et un tableau de bord de métriques ; (3) un notebook Jupyter
      et un script d'évaluation reproductible sur 10 cas cliniques synthétiques atteignant <strong>{summary['top1_accuracy']}%</strong>
      de précision Top-1, <strong>{summary['triage_accuracy']}%</strong> de précision de triage et
      <strong>{summary['safety_checks_passed']}/{summary['safety_checks_total']}</strong> alertes de sécurité médicamenteuse.
    </p>

    <div class="callout">
      <div class="callout-title">Livrables du projet</div>
      <code>RespiratoryDiseases.owl</code> (OWL 2 DL / RDF-XML) · <code>app.py</code> &amp; <code>src/</code> (moteur &amp; API REST) ·
      <code>static/index.html</code> (SPA hors ligne) · <code>data/patients_hospital.json</code> (10 cas de validation) ·
      <code>notebook_rcr_ontologie.ipynb</code> · <code>scripts/</code> (construction, évaluation, figures et rapport PDF).
    </div>

    <h2 class="section">Sommaire</h2>
    <div class="toc">
      <div class="toc-row major"><span>Résumé exécutif</span><span>Page 2</span></div>
      <div class="toc-row major"><span>1. Présentation du thème et du domaine d'application</span><span>Page 3</span></div>
      <div class="toc-row minor"><span>1.1 Contexte hospitalier et enjeux de la RCR</span><span></span></div>
      <div class="toc-row minor"><span>1.2 Inspiration de la terminologie SNOMED CT</span><span></span></div>
      <div class="toc-row minor"><span>1.3 Délimitation du domaine : 10 pathologies respiratoires</span><span></span></div>
      <div class="toc-row major"><span>2. Démarche de modélisation et architecture technique</span><span>Page 4</span></div>
      <div class="toc-row minor"><span>2.1 Méthodologie et questions de compétence (CQ1–CQ5)</span><span></span></div>
      <div class="toc-row minor"><span>2.2 Architecture conceptuelle TBox, propriétés et axiomes OWL 2 DL</span><span></span></div>
      <div class="toc-row minor"><span>2.3 Choix techniques et stack logicielle</span><span></span></div>
      <div class="toc-row major"><span>3. Interface Web Interactive MediOnto RCR &amp; UX</span><span>Page 6</span></div>
      <div class="toc-row minor"><span>3.1 Principes de conception et architecture autonome hors ligne</span><span></span></div>
      <div class="toc-row minor"><span>3.2 Parcours des quatre modules de l'application</span><span></span></div>
      <div class="toc-row major"><span>4. Résultats, requêtes SPARQL et évaluation quantitative</span><span>Page 8</span></div>
      <div class="toc-row minor"><span>4.1 Métriques de l'ontologie et requêtes SPARQL 1.1</span><span></span></div>
      <div class="toc-row minor"><span>4.2 Graphe sémantique et raisonnement méréologique</span><span></span></div>
      <div class="toc-row minor"><span>4.3 Évaluation sur la cohorte hospitalière et nuance méthodologique</span><span></span></div>
      <div class="toc-row major"><span>5. Analyse critique : limites et perspectives</span><span>Page 11</span></div>
      <div class="toc-row major"><span>Conclusion</span><span>Page 11</span></div>
      <div class="toc-row major"><span>Bibliographie et références</span><span>Page 11</span></div>
    </div>
  </section>

  <!-- ======================= CHAPITRE 1 ======================= -->
  <section class="page-break">
    <h1 class="chapter"><span class="ch-num">1.</span>Présentation du thème et du domaine d'application</h1>

    <h2 class="section">1.1 Contexte hospitalier et enjeux de la RCR</h2>
    <p>
      Dans un service hospitalier de pneumologie ou d'accueil des urgences, la prise en charge d'un patient présentant
      une symptomatologie respiratoire repose sur l'intégration rapide de données hétérogènes : symptômes cliniques
      (toux sèche ou productive, dyspnée, douleur thoracique, fièvre, anosmie), constantes vitales (température
      corporelle, saturation en oxygène SpO₂), facteurs de risque (tabagisme, âge, immunodépression, allergies
      médicamenteuses), localisation anatomique et agents pathogènes suspectés.
    </p>
    <p>
      Une base de données relationnelle classique stocke ces éléments de manière tabulaire sans en capturer la
      sémantique médicale implicite (par exemple, qu'une atteinte des alvéoles pulmonaires implique mécaniquement une
      atteinte des poumons et des voies respiratoires inférieures, ou qu'une allergie à la pénicilline contre-indique
      l'amoxicilline). La <strong>Représentation des Connaissances et le Raisonnement (RCR)</strong> via les standards
      du Web Sémantique (RDF/RDFS, OWL 2 DL, SPARQL 1.1) permet de formaliser explicitement ce savoir clinique et
      d'automatiser des inférences explicables.
    </p>

    <h2 class="section">1.2 Inspiration de la terminologie SNOMED CT</h2>
    <p>
      <strong>SNOMED CT</strong> (<em>Systematized Nomenclature of Medicine — Clinical Terms</em>) constitue la
      terminologie clinique de référence internationale. Notre ontologie reprend trois de ses principes fondateurs :
    </p>
    <ul>
      <li><strong>Séparation en axes conceptuels orthogonaux et disjoints :</strong> Maladies (<em>Disorder</em>), Symptômes (<em>Finding</em>), Organes (<em>Body Structure</em>), Médicaments (<em>Pharmaceutical Product</em>), Pathogènes (<em>Organism</em>), Facteurs de risque et Patients, déclarés mutuellement disjoints via <code>owl:AllDisjointClasses</code>.</li>
      <li><strong>Traçabilité terminologique explicite :</strong> ajout des propriétés d'annotation <code>:snomedCode</code> (78 concepts alignés sur des codes réels, ex. <code>82272006</code> pour la rhinopharyngite aiguë, <code>385093006</code> pour la pneumonie communautaire, <code>195967001</code> pour l'asthme bronchique, <code>372687004</code> pour l'amoxicilline) et <code>:icd10Code</code> pour les pathologies.</li>
      <li><strong>Modélisation méréologique SEP (<em>Structure–Entire–Part</em>) :</strong> relation transitive <code>:partOf</code> permettant de propager automatiquement l'atteinte d'un sous-organe vers son système contenant.</li>
    </ul>

    <h2 class="section">1.3 Délimitation du domaine : 10 pathologies respiratoires</h2>
    <p>
      En conservant l'intégralité du noyau initial de <code>RespiratoryDiseases.owl</code> (rhinopharyngite aiguë,
      4 virus, 8 symptômes initiaux, 3 structures nasales et 4 facteurs de risque), le domaine a été consolidé autour
      de <strong>10 pathologies respiratoires hospitalières majeures</strong> couvrant l'ensemble du spectre clinique :
    </p>
    <table>
      <thead>
        <tr>
          <th style="width:27%;">Catégorie clinique</th>
          <th style="width:39%;">Pathologies modélisées</th>
          <th style="width:34%;">Codes SNOMED CT (CIM-10)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Voies respiratoires supérieures</strong></td>
          <td>Rhinopharyngite aiguë, Sinusite aiguë, Pharyngite / Angine aiguë</td>
          <td class="mono small">82272006 (J00), 195653007 (J01), 27321001 (J02)</td>
        </tr>
        <tr>
          <td><strong>Voies respiratoires inférieures</strong></td>
          <td>Bronchite aiguë, Pneumonie communautaire, Grippe saisonnière, COVID-19</td>
          <td class="mono small">10509002 (J20), 385093006 (J18), 6142004 (J10), 1119302008 (U07.1)</td>
        </tr>
        <tr>
          <td><strong>Pathologies chroniques</strong></td>
          <td>Asthme bronchique, BPCO, Rhinite allergique</td>
          <td class="mono small">195967001 (J45), 13645005 (J44), 61582000 (J30)</td>
        </tr>
      </tbody>
    </table>
  </section>

  <!-- ======================= CHAPITRE 2 ======================= -->
  <section class="page-break">
    <h1 class="chapter"><span class="ch-num">2.</span>Démarche de modélisation et architecture technique</h1>

    <h2 class="section">2.1 Méthodologie et questions de compétence (CQ1–CQ5)</h2>
    <p>
      La conception de <code>RespiratoryDiseases.owl</code> suit une démarche itérative inspirée de
      <em>Methontology</em> et du guide <em>Ontology Development 101</em>, structurée autour de cinq questions de
      compétence cliniques :
    </p>
    <ul>
      <li><strong>CQ1 :</strong> Quelles pathologies expliquent un ensemble donné de symptômes et de facteurs de risque ?</li>
      <li><strong>CQ2 :</strong> Si une pneumonie affecte les <code>Alveoli</code>, le système déduit-il automatiquement l'atteinte des <code>Lungs</code> et du <code>LowerRespiratoryTract</code> ?</li>
      <li><strong>CQ3 :</strong> Quelles pathologies relèvent d'une étiologie virale vs bactérienne afin de guider le bon usage des antibiotiques ?</li>
      <li><strong>CQ4 :</strong> Quels patients doivent être classés automatiquement en urgence respiratoire (<code>UrgentTriagePatient</code>) ?</li>
      <li><strong>CQ5 :</strong> Quels médicaments recommandés doivent être écartés face aux allergies ou antécédents du patient ?</li>
    </ul>

    <h2 class="section">2.2 Architecture conceptuelle (TBox) et axiomes OWL 2 DL</h2>
    <table>
      <thead>
        <tr>
          <th style="width:18%;">Axe</th>
          <th style="width:21%;">Super-classe</th>
          <th style="width:10%;" class="center">Classes</th>
          <th style="width:51%;">Exemples de concepts et codes SNOMED CT</th>
        </tr>
      </thead>
      <tbody>
        {tbox_rows_html}
      </tbody>
    </table>

    <h3 class="sub">Propriétés objet et chaîne méréologique OWL 2</h3>
    <p>
      L'ontologie définit <strong>17 propriétés objet</strong> incluant des paires inverses
      (<code>hasSymptom ↔ isSymptomOf</code>, <code>affects ↔ affectedBy</code>, <code>causedBy ↔ causes</code>,
      <code>treatedBy ↔ treats</code>, <code>partOf ↔ hasPart</code>), des propriétés transitives
      (<code>partOf</code>, <code>hasPart</code>) et un axiome de chaîne de propriétés :
    </p>
    <div class="formula-box">
      affects &nbsp;∘&nbsp; partOf &nbsp;⊑&nbsp; affects
    </div>
    <p>
      Ainsi, lorsqu'une pathologie comme <code>CommunityAcquiredPneumonia</code> affecte <code>Alveoli</code> et que
      <code>Alveoli partOf Lungs partOf LowerRespiratoryTract partOf RespiratorySystem</code>, le raisonneur déduit
      automatiquement l'atteinte de l'ensemble de la chaîne anatomique.
    </p>

    <h3 class="sub">Classes définies (<code>owl:equivalentClass</code>) pour la classification automatique</h3>
    <div class="axiom-grid">
      <div><strong>InfectiousDisease</strong> ≡ Disease ⊓ ∃causedBy.Pathogen</div>
      <div><strong>ViralRespiratoryDisease</strong> ≡ RespiratoryDisease ⊓ ∃causedBy.Virus</div>
      <div><strong>BacterialRespiratoryDisease</strong> ≡ RespiratoryDisease ⊓ ∃causedBy.Bacteria</div>
      <div><strong>UpperRespiratoryTractDisease</strong> ≡ RespiratoryDisease ⊓ ∃affects.UpperRespiratoryTract</div>
      <div><strong>LowerRespiratoryTractDisease</strong> ≡ RespiratoryDisease ⊓ ∃affects.LowerRespiratoryTract</div>
      <div><strong>UrgentTriagePatient</strong> ≡ Patient ⊓ ∃presentsSymptom.(Dyspnea ⊔ ChestPain ⊔ HighFever)</div>
    </div>

    <h2 class="section">2.3 Choix techniques et stack logicielle</h2>
    <ul>
      <li><strong>Normalisation RDF/XML standard :</strong> passage du format OWL/XML initial (préfixe résiduel <code>untitled-ontology-3</code>) vers RDF/XML avec un <code>xml:base</code> unifié, assurant une compatibilité totale entre <strong>Protégé Desktop (HermiT/Pellet)</strong>, <strong>RDFLib</strong> et <strong>Owlready2</strong>.</li>
      <li><strong>Moteur d'inférence hybride Python (<code>src/ontology_manager.py</code>) :</strong> combine Owlready2 et RDFLib pour exécuter sans latence de JVM la fermeture transitive <code>partOf+</code>, la propagation <code>affects ∘ partOf</code>, la classification <code>EquivalentClass</code> et le point d'accès SPARQL 1.1.</li>
      <li><strong>Moteur diagnostique pondéré et explicable (<code>src/diagnostic_engine.py</code>) :</strong> associe subsomption OWL (ex. <code>DryCough ⊑ Cough</code>), pondération clinique des symptômes spécifiques (<code>Anosmia</code>, <code>Wheezing</code>, <code>FacialPain</code>, <code>Dyspnea</code>), règles vitales (T ≥ 38,5 °C ⇒ <code>HighFever</code> ; SpO₂ ≤ 93 % ⇒ <code>UrgentTriagePatient</code>), métadonnées cliniques (<code>severityLevel</code>, <code>isContagious</code>, <code>typicalDurationDays</code>, <code>clinicalGuideline</code>), ciblage symptomatique (<code>treatsSymptom</code>), statut d'ordonnance (<code>requiresPrescription</code>) et filtrage de sécurité <code>contraindicatedFor</code>.</li>
      <li><strong>Serveur HTTP léger (<code>src/web_app.py</code>) :</strong> API REST (<code>/api/bootstrap</code>, <code>/api/diagnose</code>, <code>/api/sparql</code>, <code>/api/graph</code>) servant une interface autonome et les ressources locales (dont <code>static/vendor/gsap.min.js</code>) utilisables entièrement hors ligne.</li>
    </ul>

    <h3 class="sub">Validation structurelle et cohérence sous Protégé Desktop</h3>
    <p>
      L'ouverture de <code>RespiratoryDiseases.owl</code> dans Protégé Desktop (v5.6.9, OWL API 4.5.29) confirme la
      cohérence logique de l'ontologie : le raisonneur actif classe automatiquement les pathologies sous leurs classes
      définies (<code>BacterialRespiratoryDisease</code>, <code>ViralRespiratoryDisease</code>,
      <code>Upper/LowerRespiratoryTractDisease</code>, etc.) et le journal d'exécution ne rapporte aucune erreur ni
      incohérence.
    </p>
    <div class="figure-row-2">
      {protege_fig}
      {protege_reasoner_fig}
    </div>
  </section>

  <!-- ======================= CHAPITRE 3 : INTERFACE WEB & UX ======================= -->
  <section class="page-break">
    <h1 class="chapter"><span class="ch-num">3.</span>Interface Web Interactive MediOnto RCR &amp; UX</h1>

    <h2 class="section">3.1 Principes de conception et autonomie hors ligne</h2>
    <p>
      Pour rendre le raisonnement ontologique immédiatement manipulable par un clinicien ou lors de la soutenance,
      l'interface utilisateur (<code>static/index.html</code>) adopte une ergonomie <strong>Soft Bento Hospital</strong>
      claire et structurée en cartes modulaires, animée avec <strong>GSAP hébergé localement</strong>
      (<code>static/vendor/gsap.min.js</code>) et <strong>zéro dépendance CDN externe</strong> afin de garantir un
      fonctionnement 100 % hors ligne sur ordinateur comme sur mobile.
    </p>

    <h2 class="section">3.2 Parcours des quatre modules applicatifs</h2>
    <p>
      <strong>Onglet 1 — Diagnostic &amp; Triage :</strong> formulaire clinique permettant de charger un cas ABox ou de
      saisir manuellement constantes vitales, symptômes et facteurs de risque. Les cartes Bento affichent le triage OWL,
      la durée typique et contagiosité, la recommandation <code>clinicalGuideline</code>, les diagnostics différentiels,
      les médicaments avec statut d'ordonnance (<code>requiresPrescription</code>) et symptômes soulagés
      (<code>treatsSymptom</code>), ainsi que la trace d'inférence.
    </p>
    {ui_diag}

    <p>
      <strong>Onglet 2 — Explorateur de Graphe Ontologique :</strong> rendu interactif des concepts et relations OWL
      (<code>hasSymptom</code>, <code>affects</code>, <code>causedBy</code>, <code>treatedBy</code>,
      <code>treatsSymptom</code>, <code>hasRiskFactor</code>, <code>partOf</code>), avec glisser-déposer des nœuds,
      panoramique, zoom, filtrage par catégorie et inspection des codes SNOMED CT.
    </p>
    {ui_graph}
  </section>

  <section class="page-break">
    <p>
      <strong>Onglet 3 — Console SPARQL 1.1 :</strong> éditeur monospace sombre avec exécution rapide par
      <code>Ctrl+Entrée</code>, copie de la requête, indicateur d'état et temps d'exécution en millisecondes, badges
      visuels pour les concepts <code>:Concept</code> et les codes SNOMED/CIM-10, filtrage instantané des lignes et
      <strong>export CSV</strong> en un clic.
    </p>
    {ui_sparql}

    <p>
      <strong>Onglet 4 — Métriques &amp; Cohorte Hospitalière :</strong> indicateurs clés TBox/ABox, graphique en
      barres de répartition des classes OWL par axe sémantique, tableau interactif de la cohorte hospitalière (avec
      bouton <em>Analyser</em> renvoyant directement le patient vers le moteur de diagnostic) et vue méréologique
      distinguant organes directs et organes inférés via <code>partOf+</code>.
    </p>
    {ui_metrics}
  </section>

  <!-- ======================= CHAPITRE 4 : RÉSULTATS ======================= -->
  <section class="page-break">
    <h1 class="chapter"><span class="ch-num">4.</span>Résultats, requêtes SPARQL et évaluation quantitative</h1>

    <div class="kpi-row">
      <div class="kpi-box"><div class="kval">{metrics['total_classes']}</div><div class="klbl">Classes OWL</div></div>
      <div class="kpi-box"><div class="kval">{metrics['total_triples']}</div><div class="klbl">Triplets RDF</div></div>
      <div class="kpi-box"><div class="kval">{metrics['snomed_mapped_concepts']}</div><div class="klbl">Codes SNOMED CT</div></div>
      <div class="kpi-box"><div class="kval">{metrics['total_individuals']}</div><div class="klbl">Individus (ABox)</div></div>
    </div>

    <h2 class="section">4.1 Couverture de l'ontologie et requêtes SPARQL 1.1</h2>
    <p>
      Onze requêtes SPARQL 1.1 prédéfinies dans <code>src/sparql_queries.py</code> illustrent l'exploitation concrète
      de la base de connaissances (catalogue terminologique, restrictions existentielles, distinction virus/bactéries,
      contre-indications, chemins de propriétés transitifs <code>:partOf+</code>, métadonnées cliniques, soulagement
      symptomatique et suivi des dossiers patients ABox).
    </p>
    <table>
      <thead>
        <tr>
          <th style="width:7%;" class="center">ID</th>
          <th style="width:81%;">Intitulé &amp; objectif de la requête SPARQL 1.1</th>
          <th style="width:12%;" class="center">Résultats</th>
        </tr>
      </thead>
      <tbody>
        {"".join(sparql_rows_html)}
      </tbody>
    </table>
    {fig1}
  </section>

  <section class="page-break">
    <h2 class="section">4.2 Graphe sémantique et raisonnement méréologique</h2>
    <p>
      La figure 8 illustre le maillage sémantique multi-relationnel centré sur deux pathologies majeures
      (pneumonie aiguë communautaire et asthme bronchique), tandis que la figure 9 met en évidence la fermeture
      transitive <code>partOf+</code> et la chaîne <code>affects ∘ partOf ⊑ affects</code> entre les voies
      respiratoires supérieures et inférieures.
    </p>
    {fig2}
    {fig3}
  </section>

  <section class="page-break">
    <h2 class="section">4.3 Évaluation quantitative sur la cohorte hospitalière</h2>
    <p>
      L'exécution du benchmark automatisé <code>scripts/evaluate_system.py</code> sur les
      <strong>{summary['total_cases']} cas cliniques étiquetés</strong> de <code>data/patients_hospital.json</code>
      produit les métriques suivantes :
    </p>
    <div class="kpi-row">
      <div class="kpi-box"><div class="kval">{summary['top1_accuracy']}%</div><div class="klbl">Précision Top-1</div></div>
      <div class="kpi-box"><div class="kval">{summary['top3_accuracy']}%</div><div class="klbl">Précision Top-3</div></div>
      <div class="kpi-box"><div class="kval">{summary['triage_accuracy']}%</div><div class="klbl">Précision Triage</div></div>
      <div class="kpi-box"><div class="kval">{summary['safety_checks_passed']}/{summary['safety_checks_total']}</div><div class="klbl">Contre-indications</div></div>
    </div>

    <table>
      <thead>
        <tr>
          <th style="width:10%;">Cas</th>
          <th style="width:16%;">Patient</th>
          <th style="width:20%;">Attendu</th>
          <th style="width:20%;">Prédit (Top-1)</th>
          <th style="width:8%;" class="center">Score</th>
          <th style="width:10%;" class="center">Triage</th>
          <th style="width:16%;" class="center">Sécurité</th>
        </tr>
      </thead>
      <tbody>
        {"".join(eval_rows_html)}
      </tbody>
    </table>

    {fig4}

    <div class="callout warn">
      <div class="callout-title">* Nuance méthodologique importante sur le score de 100 %</div>
      Les 10 cas cliniques de <code>data/patients_hospital.json</code> sont des <strong>cas synthétiques conçus pour
      couvrir de manière équilibrée les 10 pathologies modélisées</strong> (1 cas représentatif par pathologie, dont
      2 scénarios de contre-indication médicamenteuse). Le résultat de <strong>100,0 %</strong> constitue donc une
      <strong>validation fonctionnelle et sémantique</strong> de la cohérence du moteur de raisonnement, et ne doit
      pas être interprété comme une performance statistique généralisable à des dossiers hospitaliers réels bruités
      ou présentant des comorbidités multiples.
    </div>
  </section>

  <!-- ======================= CHAPITRE 5 & CONCLUSION ======================= -->
  <section class="page-break">
    <h1 class="chapter"><span class="ch-num">5.</span>Analyse critique : limites et perspectives</h1>

    <h2 class="section">5.1 Limites actuelles</h2>
    <ul>
      <li><strong>Hypothèse du monde ouvert (OWA) vs diagnostic fermé :</strong> OWL 2 DL repose sur l'OWA (l'absence d'un symptôme dans le dossier ne signifie pas son absence clinique réelle). Le classement différentiel exige donc une évaluation algorithmique en monde fermé dans la couche Python.</li>
      <li><strong>Absence d'incertitude probabiliste native :</strong> les restrictions existentielles (<code>hasSymptom some Fever</code>) sont booléennes et ne capturent pas la prévalence statistique d'un symptôme. La pondération clinique (<code>SYMPTOM_SPECIFICITY_WEIGHTS</code>) a dû être externalisée en Python.</li>
      <li><strong>Périmètre clinique ciblé et absence de paraclinique :</strong> le système couvre 10 pathologies respiratoires sur base clinique et vitale, sans intégrer encore d'imagerie (radiographie thoracique) ni d'examens biologiques (CRP, PCR virale, gaz du sang).</li>
      <li><strong>Persistance en mémoire vive et taille du benchmark :</strong> le graphe RDF est chargé en RAM au démarrage (optimal sous 5 000 triplets mais non extensible à des millions de dossiers), et la validation porte sur 10 cas synthétiques sans cas ambigus ni comorbidités croisées.</li>
    </ul>

    <h2 class="section">5.2 Perspectives d'amélioration</h2>
    <ul>
      <li><strong>Modélisation probabiliste ou floue (PR-OWL / Fuzzy OWL / Réseaux Bayésiens) :</strong> pondérer les relations <code>hasSymptom</code> à partir de données épidémiologiques réelles.</li>
      <li><strong>Règles SWRL et scores cliniques hospitaliers :</strong> formaliser des scores standardisés tels que <strong>CURB-65</strong> (sévérité de la pneumonie) et le <strong>score de Centor</strong> (angine bactérienne) et intégrer les examens complémentaires.</li>
      <li><strong>Triplestore et interopérabilité HL7 FHIR :</strong> migrer la persistance ABox vers <strong>Ontotext GraphDB</strong> ou <strong>Apache Jena Fuseki</strong> et connecter le dossier patient aux ressources standardisées <strong>HL7 FHIR</strong> (<code>Condition</code>, <code>Observation</code>, <code>MedicationRequest</code>).</li>
      <li><strong>Évaluation clinique élargie :</strong> tester l'application sur une cohorte hospitalière anonymisée plus large incluant des cas atypiques et soumettre les règles à un comité de médecins pneumologues.</li>
    </ul>

    <h1 class="chapter" style="margin-top:9px;">Conclusion</h1>
    <p>
      Ce projet démontre concrètement l'apport des ontologies <strong>OWL 2 DL</strong> inspirées de
      <strong>SNOMED CT</strong> pour la représentation formelle des connaissances médicales et l'aide à la décision
      explicable en milieu hospitalier. L'écosystème réalisé — associant une ontologie normalisée
      (<code>RespiratoryDiseases.owl</code>), un moteur d'inférence hybride, une interface Web moderne utilisable hors
      ligne, une console <strong>SPARQL 1.1</strong>, un notebook reproductible et un benchmark automatisé — fournit
      un prototype complet, rigoureux et extensible.
    </p>

    <h1 class="chapter" style="margin-top:9px;">Bibliographie et références</h1>
    <ul class="bib-list">
      <li><span class="bib-ref">[1]</span><span><strong>W3C OWL Working Group.</strong> (2012). <em>OWL 2 Web Ontology Language Document Overview (Second Edition)</em>. World Wide Web Consortium. <a href="https://www.w3.org/TR/owl2-overview/">w3.org/TR/owl2-overview</a></span></li>
      <li><span class="bib-ref">[2]</span><span><strong>W3C SPARQL Working Group.</strong> (2013). <em>SPARQL 1.1 Query Language</em>. World Wide Web Consortium. <a href="https://www.w3.org/TR/sparql11-query/">w3.org/TR/sparql11-query</a></span></li>
      <li><span class="bib-ref">[3]</span><span><strong>SNOMED International.</strong> <em>SNOMED CT Starter Guide &amp; Clinical Terminology Reference</em>. <a href="https://www.snomed.org/">snomed.org</a></span></li>
      <li><span class="bib-ref">[4]</span><span><strong>Organisation Mondiale de la Santé (OMS).</strong> <em>Classification statistique internationale des maladies et des problèmes de santé connexes (CIM-10 / ICD-10)</em>.</span></li>
      <li><span class="bib-ref">[5]</span><span><strong>Noy, N. F., &amp; McGuinness, D. L.</strong> (2001). <em>Ontology Development 101: A Guide to Creating Your First Ontology</em>. Stanford Knowledge Systems Laboratory Technical Report KSL-01-05.</span></li>
      <li><span class="bib-ref">[6]</span><span><strong>Fernández-López, M., Gómez-Pérez, A., &amp; Juristo, N.</strong> (1997). <em>Methontology: From Ontological Art Towards Ontological Engineering</em>. AAAI Spring Symposium.</span></li>
      <li><span class="bib-ref">[7]</span><span><strong>Musen, M. A.</strong> (2015). <em>The Protégé Project: A Look Back and a Look Forward</em>. AI Matters, 1(4), 4–12.</span></li>
      <li><span class="bib-ref">[8]</span><span><strong>Lamy, J.-B.</strong> (2017). <em>Owlready: Ontology-oriented programming in Python with automatic classification and high level constructs for biomedical ontologies</em>. Artificial Intelligence in Medicine, 80, 11–28.</span></li>
      <li><span class="bib-ref">[9]</span><span><strong>RDFLib Team.</strong> <em>RDFLib: A Python library for working with RDF and SPARQL 1.1</em>. <a href="https://rdflib.readthedocs.io/">rdflib.readthedocs.io</a></span></li>
    </ul>
  </section>

</body>
</html>
"""


def build_pdf() -> Path:
    om = OntologyManager()
    metrics = om.get_metrics()
    summary = evaluate()

    html_content = build_html(om, metrics, summary)
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html_content, encoding="utf-8")

    browser = find_browser()
    cmd = [
        str(browser),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        file_uri(OUT_HTML),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if not OUT_PDF.exists():
        raise RuntimeError(f"Échec de la génération PDF (code {res.returncode}) : {res.stderr}")
    return OUT_PDF


if __name__ == "__main__":
    pdf = build_pdf()
    print(f"Generated PDF report: {pdf} ({pdf.stat().st_size:,} bytes)")
