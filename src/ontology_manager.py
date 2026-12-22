"""
Ontology Manager & Semantic Reasoner for RespiratoryDiseases.owl.

Loads the SNOMED CT-inspired OWL 2 DL ontology using RDFLib and Owlready2,
extracts TBox existential axioms and ABox hospital patient records,
and performs OWL reasoning (subclass closure, transitive partOf mereology,
property chain `affects o partOf -> affects`, and defined-class classification).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Set, Tuple, Any, Optional

import owlready2
from owlready2 import Restriction, ThingClass, Or, And, locstr
from rdflib import Graph, Namespace, RDF, RDFS, OWL

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OWL_PATH = ROOT_DIR / "RespiratoryDiseases.owl"
BASE_IRI = "http://www.semanticweb.org/medical/ontologies/2026/respiratory-diseases"
NS = Namespace(BASE_IRI + "#")


@dataclass
class ConceptInfo:
    name: str
    iri: str
    category: str
    label_en: str
    label_fr: str
    snomed_code: Optional[str] = None
    icd10_code: Optional[str] = None
    parents: List[str] = field(default_factory=list)
    children: List[str] = field(default_factory=list)
    inferred_classes: List[str] = field(default_factory=list)


@dataclass
class DiseaseProfile:
    name: str
    label_fr: str
    label_en: str
    snomed_code: Optional[str]
    icd10_code: Optional[str]
    category_types: List[str]
    inferred_types: List[str]
    symptoms: List[str]
    direct_organs: List[str]
    inferred_organs: List[str]
    pathogens: List[str]
    risk_factors: List[str]
    medications: List[str]
    severity_level: Optional[str] = None
    is_contagious: Optional[bool] = None
    typical_duration_days: Optional[int] = None
    clinical_guideline: Optional[str] = None


class OntologyManager:
    """Manages loading, querying, and semantic reasoning over RespiratoryDiseases.owl."""

    TOP_CATEGORIES = {
        "Disease": "Maladie",
        "Symptom": "Symptôme",
        "Medication": "Médicament",
        "AnatomicalStructure": "Organe",
        "Pathogen": "Pathogène",
        "RiskFactor": "Facteur de risque",
        "Patient": "Patient",
    }

    def __init__(self, owl_path: Path | str = DEFAULT_OWL_PATH):
        self.owl_path = Path(owl_path)
        self.rdf_graph = Graph()
        self.rdf_graph.parse(str(self.owl_path), format="xml")
        self.rdf_graph.bind("", NS)

        # Load isolated Owlready2 world so multiple instances don't collide
        self.world = owlready2.World()
        self.onto = self.world.get_ontology(str(self.owl_path)).load()

        self.concepts: Dict[str, ConceptInfo] = {}
        self.part_of_direct: Dict[str, Set[str]] = {}
        self.part_of_closure: Dict[str, Set[str]] = {}
        self.diseases: Dict[str, DiseaseProfile] = {}
        self.medication_contraindications: Dict[str, List[str]] = {}
        self.medication_symptom_relief: Dict[str, List[str]] = {}
        self.medication_requires_prescription: Dict[str, bool] = {}
        self.patients: List[Dict[str, Any]] = []

        self._extract_concepts()
        self._compute_part_of_closure()
        self._extract_medications()
        self._extract_diseases_and_reason()
        self._extract_patients_and_reason()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _get_labels(self, entity: Any) -> Tuple[str, str]:
        label_en = None
        label_fr = None
        for lbl in getattr(entity, "label", []):
            if isinstance(lbl, locstr):
                if lbl.lang == "en" and not label_en:
                    label_en = str(lbl)
                elif lbl.lang == "fr" and not label_fr:
                    label_fr = str(lbl)
            elif not label_en:
                label_en = str(lbl)
        fallback = getattr(entity, "name", str(entity))
        return (label_en or fallback, label_fr or label_en or fallback)

    def _get_top_category(self, cls: ThingClass) -> str:
        ancestors = {a.name for a in cls.ancestors()}
        for cat in self.TOP_CATEGORIES:
            if cat in ancestors:
                return cat
        return "Other"

    def _get_restrictions(self, cls: ThingClass, prop_name: str) -> List[str]:
        results: List[str] = []
        for expr in cls.is_a:
            if isinstance(expr, Restriction) and getattr(expr.property, "name", None) == prop_name:
                val = expr.value
                if isinstance(val, ThingClass):
                    results.append(val.name)
        return results

    def _get_has_value(self, cls: ThingClass, prop_name: str) -> Any:
        for expr in cls.is_a:
            if (
                isinstance(expr, Restriction)
                and expr.type == owlready2.VALUE
                and getattr(expr.property, "name", None) == prop_name
            ):
                return expr.value
        return None

    def _extract_concepts(self) -> None:
        for cls in self.onto.classes():
            if cls.name == "Thing":
                continue
            label_en, label_fr = self._get_labels(cls)
            snomed = cls.snomedCode[0] if getattr(cls, "snomedCode", []) else None
            icd10 = cls.icd10Code[0] if getattr(cls, "icd10Code", []) else None
            parents = [p.name for p in cls.is_a if isinstance(p, ThingClass) and p.name != "Thing"]
            category = self._get_top_category(cls)
            self.concepts[cls.name] = ConceptInfo(
                name=cls.name,
                iri=cls.iri,
                category=category,
                label_en=label_en,
                label_fr=label_fr,
                snomed_code=snomed,
                icd10_code=icd10,
                parents=parents,
            )

        for name, info in self.concepts.items():
            for parent_name in info.parents:
                if parent_name in self.concepts:
                    self.concepts[parent_name].children.append(name)

    def _compute_part_of_closure(self) -> None:
        """Compute transitive closure for AnatomicalStructure `partOf`."""
        for cls in self.onto.classes():
            if self._get_top_category(cls) == "AnatomicalStructure":
                direct = set(self._get_restrictions(cls, "partOf"))
                self.part_of_direct[cls.name] = direct

        # Transitive closure (BFS/DFS per organ)
        for organ in self.part_of_direct:
            visited: Set[str] = set()
            stack = list(self.part_of_direct.get(organ, set()))
            while stack:
                curr = stack.pop()
                if curr not in visited:
                    visited.add(curr)
                    stack.extend(self.part_of_direct.get(curr, set()))
            self.part_of_closure[organ] = visited

    def _extract_medications(self) -> None:
        for cls in self.onto.classes():
            if self._get_top_category(cls) == "Medication":
                contras = self._get_restrictions(cls, "contraindicatedFor")
                reliefs = self._get_restrictions(cls, "treatsSymptom")
                req_rx = self._get_has_value(cls, "requiresPrescription")
                if contras:
                    self.medication_contraindications[cls.name] = contras
                if reliefs:
                    self.medication_symptom_relief[cls.name] = reliefs
                if req_rx is not None:
                    self.medication_requires_prescription[cls.name] = bool(req_rx)

    def _is_subclass_of(self, cls_name: str, ancestor_name: str) -> bool:
        cls = self.onto[cls_name]
        if not cls:
            return False
        return ancestor_name in {a.name for a in cls.ancestors()}

    def _extract_diseases_and_reason(self) -> None:
        """Extract leaf/concrete respiratory diseases and execute OWL DL-style inference."""
        abstract_disease_classes = {
            "Disease",
            "RespiratoryDisease",
            "UpperRespiratoryTractDisease",
            "LowerRespiratoryTractDisease",
            "ChronicRespiratoryDisease",
            "InfectiousDisease",
            "ViralRespiratoryDisease",
            "BacterialRespiratoryDisease",
            "SevereRespiratoryDisease",
        }

        for cls in self.onto.classes():
            if self._get_top_category(cls) != "Disease" or cls.name in abstract_disease_classes:
                continue

            info = self.concepts[cls.name]
            symptoms = self._get_restrictions(cls, "hasSymptom")
            direct_organs = self._get_restrictions(cls, "affects")
            pathogens = self._get_restrictions(cls, "causedBy")
            risk_factors = self._get_restrictions(cls, "hasRiskFactor")
            medications = self._get_restrictions(cls, "treatedBy")
            severity_level = self._get_has_value(cls, "severityLevel")
            is_contagious = self._get_has_value(cls, "isContagious")
            typical_duration_days = self._get_has_value(cls, "typicalDurationDays")
            guideline_vals = getattr(cls, "clinicalGuideline", [])
            clinical_guideline = str(guideline_vals[0]) if guideline_vals else None

            # Property chain inference: affects o partOf -> affects
            inferred_organs_set: Set[str] = set(direct_organs)
            for org in direct_organs:
                inferred_organs_set.update(self.part_of_closure.get(org, set()))
            inferred_organs = sorted(inferred_organs_set)

            # EquivalentClass / Defined Class Inference
            inferred_types: List[str] = []
            if pathogens:
                inferred_types.append("InfectiousDisease")
            if any(self._is_subclass_of(p, "Virus") for p in pathogens):
                inferred_types.append("ViralRespiratoryDisease")
            if any(self._is_subclass_of(p, "Bacteria") for p in pathogens):
                inferred_types.append("BacterialRespiratoryDisease")
            if "UpperRespiratoryTract" in inferred_organs_set or any(
                self._is_subclass_of(o, "UpperRespiratoryTract") for o in inferred_organs_set
            ):
                inferred_types.append("UpperRespiratoryTractDisease")
            if "LowerRespiratoryTract" in inferred_organs_set or any(
                self._is_subclass_of(o, "LowerRespiratoryTract") for o in inferred_organs_set
            ):
                inferred_types.append("LowerRespiratoryTractDisease")
            if "Dyspnea" in symptoms:
                inferred_types.append("SevereRespiratoryDisease")

            info.inferred_classes = inferred_types

            self.diseases[cls.name] = DiseaseProfile(
                name=cls.name,
                label_fr=info.label_fr,
                label_en=info.label_en,
                snomed_code=info.snomed_code,
                icd10_code=info.icd10_code,
                category_types=info.parents,
                inferred_types=inferred_types,
                symptoms=symptoms,
                direct_organs=direct_organs,
                inferred_organs=inferred_organs,
                pathogens=pathogens,
                risk_factors=risk_factors,
                medications=medications,
                severity_level=str(severity_level) if severity_level is not None else None,
                is_contagious=bool(is_contagious) if is_contagious is not None else None,
                typical_duration_days=int(typical_duration_days) if typical_duration_days is not None else None,
                clinical_guideline=clinical_guideline,
            )

    def _classify_patient_owl(self, symptom_classes: Set[str]) -> List[str]:
        """Classify a patient against OWL EquivalentClass definitions."""
        inferred: List[str] = []
        if symptom_classes & {"Dyspnea", "ChestPain", "HighFever"}:
            inferred.append("UrgentTriagePatient")
        if "HighFever" in symptom_classes and "ProductiveCough" in symptom_classes:
            inferred.append("SuspectedBacterialPatient")
        if "RunnyNose" in symptom_classes and "Sneezing" in symptom_classes:
            inferred.append("SuspectedViralUpperPatient")
        if "Wheezing" in symptom_classes and "Dyspnea" in symptom_classes:
            inferred.append("SuspectedAsthmaPatient")
        return inferred

    def _extract_patients_and_reason(self) -> None:
        patient_cls = self.onto["Patient"]
        if not patient_cls:
            return

        for ind in patient_cls.instances():
            symptoms = [s.is_a[0].name for s in getattr(ind, "presentsSymptom", []) if s.is_a]
            risks = [r.is_a[0].name for r in getattr(ind, "hasRiskProfile", []) if r.is_a]
            diagnosed = [d.is_a[0].name for d in getattr(ind, "diagnosedWith", []) if d.is_a]
            prescribed = [m.is_a[0].name for m in getattr(ind, "prescribedMedication", []) if m.is_a]
            severity = ind.severityLevel[0] if getattr(ind, "severityLevel", []) else None
            inferred_classes = self._classify_patient_owl(set(symptoms))
            self.patients.append({
                "id": ind.name,
                "name": ind.patientName[0] if getattr(ind, "patientName", []) else ind.name,
                "age": ind.patientAge[0] if getattr(ind, "patientAge", []) else None,
                "temperature": ind.bodyTemperature[0] if getattr(ind, "bodyTemperature", []) else None,
                "spo2": ind.oxygenSaturation[0] if getattr(ind, "oxygenSaturation", []) else None,
                "severity_level": str(severity) if severity is not None else None,
                "symptoms": symptoms,
                "risk_factors": risks,
                "diagnosed_with": diagnosed,
                "diagnosed_with_fr": [self.concepts[d].label_fr for d in diagnosed if d in self.concepts],
                "prescribed_medications": prescribed,
                "prescribed_medications_fr": [self.concepts[m].label_fr for m in prescribed if m in self.concepts],
                "inferred_triage_classes": inferred_classes,
            })

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def get_concepts_by_category(self, category: str) -> List[Dict[str, Any]]:
        items = []
        for c in self.concepts.values():
            if c.category == category and c.name != category:
                items.append({
                    "name": c.name,
                    "label_fr": c.label_fr,
                    "label_en": c.label_en,
                    "snomed_code": c.snomed_code,
                    "icd10_code": c.icd10_code,
                    "parents": c.parents,
                    "inferred_classes": c.inferred_classes,
                })
        return sorted(items, key=lambda x: x["label_fr"])

    def get_metrics(self) -> Dict[str, Any]:
        counts_by_cat: Dict[str, int] = {}
        snomed_count = 0
        for c in self.concepts.values():
            counts_by_cat[c.category] = counts_by_cat.get(c.category, 0) + 1
            if c.snomed_code:
                snomed_count += 1

        return {
            "total_triples": len(self.rdf_graph),
            "total_classes": len(self.concepts),
            "total_object_properties": len(list(self.onto.object_properties())),
            "total_data_properties": len(list(self.onto.data_properties())),
            "total_annotation_properties": len(list(self.onto.annotation_properties())),
            "total_individuals": len(list(self.onto.individuals())),
            "snomed_mapped_concepts": snomed_count,
            "categories": counts_by_cat,
            "diseases_count": len(self.diseases),
            "patients_count": len(self.patients),
        }

    def get_knowledge_graph(self, focus_disease: Optional[str] = None) -> Dict[str, Any]:
        """Export nodes and edges for interactive graph visualization."""
        nodes: Dict[str, Dict[str, Any]] = {}
        edges: List[Dict[str, str]] = []

        def ensure_node(name: str):
            if name not in nodes and name in self.concepts:
                c = self.concepts[name]
                nodes[name] = {
                    "id": name,
                    "label": c.label_fr,
                    "label_en": c.label_en,
                    "category": c.category,
                    "snomed_code": c.snomed_code or "",
                    "icd10_code": c.icd10_code or "",
                }

        target_diseases = (
            [self.diseases[focus_disease]]
            if focus_disease and focus_disease in self.diseases
            else list(self.diseases.values())
        )

        seen_treats_symptom: Set[Tuple[str, str]] = set()
        for d in target_diseases:
            ensure_node(d.name)
            for sym in d.symptoms:
                ensure_node(sym)
                edges.append({"source": d.name, "target": sym, "relation": "hasSymptom"})
            for org in d.direct_organs:
                ensure_node(org)
                edges.append({"source": d.name, "target": org, "relation": "affects"})
            for pat in d.pathogens:
                ensure_node(pat)
                edges.append({"source": d.name, "target": pat, "relation": "causedBy"})
            for rf in d.risk_factors:
                ensure_node(rf)
                edges.append({"source": d.name, "target": rf, "relation": "hasRiskFactor"})
            for med in d.medications:
                ensure_node(med)
                edges.append({"source": d.name, "target": med, "relation": "treatedBy"})
                for relieved_sym in self.medication_symptom_relief.get(med, []):
                    if relieved_sym in nodes and (med, relieved_sym) not in seen_treats_symptom:
                        seen_treats_symptom.add((med, relieved_sym))
                        edges.append({"source": med, "target": relieved_sym, "relation": "treatsSymptom"})

        # Add anatomical partOf links among included organs
        for org in list(nodes.keys()):
            if org in self.part_of_direct:
                for parent_org in self.part_of_direct[org]:
                    ensure_node(parent_org)
                    edges.append({"source": org, "target": parent_org, "relation": "partOf"})

        return {"nodes": list(nodes.values()), "edges": edges}

    def execute_sparql(self, query: str) -> Dict[str, Any]:
        """Execute an arbitrary SPARQL SELECT query against the RDF graph."""
        qres = self.rdf_graph.query(query)
        vars_list = [str(v) for v in qres.vars] if qres.vars else []
        rows: List[Dict[str, str]] = []
        for row in qres:
            row_dict = {}
            for idx, var_name in enumerate(vars_list):
                val = row[idx]
                if val is None:
                    row_dict[var_name] = ""
                else:
                    s = str(val)
                    if s.startswith(BASE_IRI + "#"):
                        s = ":" + s.split("#", 1)[1]
                    row_dict[var_name] = s
            rows.append(row_dict)
        return {"variables": vars_list, "rows": rows, "count": len(rows)}
