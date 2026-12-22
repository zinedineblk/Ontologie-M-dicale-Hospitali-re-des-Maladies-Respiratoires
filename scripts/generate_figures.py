"""
Generates high-resolution figures and semantic diagrams for the French RCR report
directly from RespiratoryDiseases.owl and the evaluation benchmark.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx

from src.ontology_manager import OntologyManager
from src.sparql_queries import PRESET_SPARQL_QUERIES
from scripts.evaluate_system import evaluate

FIG_DIR = ROOT_DIR / "docs" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def fig1_ontology_overview(om: OntologyManager) -> None:
    """Bar + breakdown chart of OWL classes, axioms, and SNOMED CT coverage."""
    metrics = om.get_metrics()
    cats = metrics["categories"]
    labels = [om.TOP_CATEGORIES.get(k, k) for k in cats.keys()]
    values = list(cats.values())
    colors = ["#ef4444", "#0284c7", "#f59e0b", "#8b5cf6", "#ec4899", "#10b981", "#475569"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    bars = ax1.barh(labels, values, color=colors[: len(labels)], edgecolor="#0f172a", linewidth=0.6)
    ax1.set_title(f"Répartition des {metrics['total_classes']} Classes OWL par Axe SNOMED CT", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Nombre de classes")
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, val in zip(bars, values):
        ax1.text(val + 0.4, bar.get_y() + bar.get_height() / 2, str(val), va="center", fontweight="bold", fontsize=9)

    sparql_titles = [f"Q{i+1}" for i in range(len(PRESET_SPARQL_QUERIES))]
    sparql_counts = [om.execute_sparql(q["query"])["count"] for q in PRESET_SPARQL_QUERIES]
    bars2 = ax2.bar(sparql_titles, sparql_counts, color="#0f766e", edgecolor="#0f172a", linewidth=0.6)
    ax2.set_title(f"Résultats des {len(PRESET_SPARQL_QUERIES)} Requêtes SPARQL Hospitalières", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Nombre de lignes retournées")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, val in zip(bars2, sparql_counts):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + 0.8, str(val), ha="center", fontweight="bold", fontsize=9)

    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig1_ontology_metrics_sparql.png", dpi=200)
    plt.close(fig)


def fig2_knowledge_graph_sample(om: OntologyManager) -> None:
    """Semantic subgraph around CommunityAcquiredPneumonia & BronchialAsthma."""
    g_pneu = om.get_knowledge_graph("CommunityAcquiredPneumonia")
    g_asth = om.get_knowledge_graph("BronchialAsthma")

    G = nx.DiGraph()
    cat_map = {}
    for n in g_pneu["nodes"] + g_asth["nodes"]:
        G.add_node(n["id"], label=n["label"], category=n["category"])
        cat_map[n["id"]] = n["category"]

    edge_labels = {}
    for e in g_pneu["edges"] + g_asth["edges"]:
        G.add_edge(e["source"], e["target"], relation=e["relation"])
        edge_labels[(e["source"], e["target"])] = e["relation"]

    color_palette = {
        "Disease": "#ef4444",
        "Symptom": "#38bdf8",
        "Medication": "#10b981",
        "AnatomicalStructure": "#f59e0b",
        "Pathogen": "#a855f7",
        "RiskFactor": "#ec4899",
    }
    node_colors = [color_palette.get(cat_map.get(n, ""), "#94a3b8") for n in G.nodes()]
    node_sizes = [1300 if cat_map.get(n) == "Disease" else 650 for n in G.nodes()]
    labels = {n: G.nodes[n]["label"].split(" (")[0] for n in G.nodes()}

    fig, ax = plt.subplots(figsize=(13, 8.5))
    pos = nx.spring_layout(G, k=1.45, iterations=90, seed=42)
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#94a3b8", arrows=True, arrowsize=13, width=1.1, alpha=0.75)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=node_colors, node_size=node_sizes, edgecolors="#0f172a", linewidths=1.1)
    nx.draw_networkx_labels(G, pos, labels=labels, ax=ax, font_size=7.8, font_weight="bold")
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, ax=ax, font_size=6.5, font_color="#334155")

    legend_handles = [
        mpatches.Patch(color=c, label=om.TOP_CATEGORIES.get(k, k))
        for k, c in color_palette.items()
    ]
    ax.legend(handles=legend_handles, loc="upper left", frameon=True, fontsize=8.5)
    ax.set_title("Sous-graphe Sémantique OWL : Pneumonie Communautaire & Asthme Bronchique", fontsize=12, fontweight="bold")
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig2_knowledge_graph_subgraph.png", dpi=200)
    plt.close(fig)


def fig3_mereology_chain(om: OntologyManager) -> None:
    """Visualizes the transitive partOf mereology and affects o partOf -> affects chain in a clean hierarchy."""
    G = nx.DiGraph()
    for organ, parents in om.part_of_direct.items():
        for p in parents:
            G.add_edge(organ, p, label="partOf")

    G.add_edge("CommunityAcquiredPneumonia", "Alveoli", label="affects (direct)")
    G.add_edge("AcuteNasopharyngitis", "NasalMucosa", label="affects (direct)")

    # Deterministic hierarchical positions (x, y) to avoid overlapping nodes
    pos = {
        "RespiratorySystem": (5.0, 5.0),
        "UpperRespiratoryTract": (2.2, 3.8),
        "LowerRespiratoryTract": (7.8, 3.8),
        "NasalCavity": (0.8, 2.5),
        "Nasopharynx": (2.0, 2.5),
        "Pharynx": (3.1, 2.5),
        "ParanasalSinuses": (4.2, 2.5),
        "Larynx": (5.2, 2.5),
        "Trachea": (6.6, 2.5),
        "Lungs": (8.6, 2.5),
        "NasalMucosa": (0.8, 1.3),
        "Bronchi": (7.5, 1.4),
        "Alveoli": (8.8, 1.4),
        "Pleura": (10.0, 1.4),
        "Bronchioles": (7.5, 0.3),
        "AcuteNasopharyngitis": (0.8, 0.2),
        "CommunityAcquiredPneumonia": (8.8, 0.2),
    }

    fig, ax = plt.subplots(figsize=(13.5, 7.2))
    colors = [
        "#ef4444" if n in ("CommunityAcquiredPneumonia", "AcuteNasopharyngitis") else "#f59e0b"
        for n in G.nodes()
    ]
    labels = {
        n: om.concepts[n].label_fr.split(" (")[0].replace(" / Gorge", "") if n in om.concepts else n
        for n in G.nodes()
    }
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#475569", arrows=True, arrowsize=14, width=1.4)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=colors, node_size=1050, edgecolors="#0f172a")
    nx.draw_networkx_labels(G, pos, labels=labels, ax=ax, font_size=8.2, font_weight="bold")
    edge_labels = {(u, v): d["label"] for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, ax=ax, font_size=7, font_color="#0f766e")
    ax.set_title("Méréologie Anatomique Transitive (partOf) et Chaîne de Propriétés (affects o partOf -> affects)", fontsize=12, fontweight="bold")
    ax.set_xlim(-0.3, 11.1)
    ax.set_ylim(-0.4, 5.6)
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig3_mereology_partof.png", dpi=200)
    plt.close(fig)


def fig4_evaluation_results() -> None:
    """Plots the 10-case diagnostic benchmark confidence & triage distribution."""
    summary = evaluate()
    details = summary["details"]
    case_labels = [f"{r['case_id']}\n({r['expected'][:14]})" for r in details]
    confs = [r["confidence"] for r in details]
    triage_colors = [
        "#dc2626" if r["triage"] == "URGENT" else ("#d97706" if r["triage"] == "MODÉRÉ" else "#16a34a")
        for r in details
    ]

    fig, ax = plt.subplots(figsize=(12, 4.8))
    bars = ax.bar(case_labels, confs, color=triage_colors, edgecolor="#0f172a", linewidth=0.7)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Score de confiance sémantique (%)")
    ax.set_title(
        f"Évaluation du Moteur Diagnostique sur 10 Cas Hospitaliers — "
        f"Précision Top-1: {summary['top1_accuracy']}% | Triage: {summary['triage_accuracy']}%",
        fontsize=11,
        fontweight="bold",
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=25, ha="right", fontsize=8)
    for bar, val in zip(bars, confs):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 1.8, f"{val}%", ha="center", fontweight="bold", fontsize=8.5)

    legend_handles = [
        mpatches.Patch(color="#dc2626", label="Triage URGENT"),
        mpatches.Patch(color="#d97706", label="Triage MODÉRÉ"),
    ]
    ax.legend(handles=legend_handles, loc="upper right", fontsize=8.5)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig4_diagnostic_evaluation.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    om = OntologyManager()
    fig1_ontology_overview(om)
    fig2_knowledge_graph_sample(om)
    fig3_mereology_chain(om)
    fig4_evaluation_results()
    print(f"Generated 4 figures in {FIG_DIR}")
