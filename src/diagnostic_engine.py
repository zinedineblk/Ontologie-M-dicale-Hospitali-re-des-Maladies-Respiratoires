"""
Semantic Clinical Diagnostic Reasoning Engine.

Combines OWL DL taxonomic subsumption, mereological `affects o partOf` propagation,
defined-class patient triage, and contraindication-aware medication recommendation.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Set, Any, Optional

from src.ontology_manager import OntologyManager, DiseaseProfile


SYMPTOM_SPECIFICITY_WEIGHTS: Dict[str, float] = {
    "Anosmia": 2.2,
    "Wheezing": 2.0,
    "FacialPain": 2.0,
    "Dyspnea": 1.8,
    "ChestPain": 1.6,
    "ProductiveCough": 1.6,
    "HighFever": 1.5,
    "Myalgia": 1.4,
    "Chills": 1.3,
    "Sneezing": 1.3,
    "RunnyNose": 1.2,
    "SoreThroat": 1.2,
    "DryCough": 1.2,
    "NasalCongestion": 1.1,
    "MildFever": 1.1,
    "Cough": 1.0,
    "Headache": 0.9,
    "Fatigue": 0.8,
}


@dataclass
class PatientInput:
    symptoms: List[str]
    risk_factors: List[str]
    age: Optional[int] = None
    temperature: Optional[float] = None
    spo2: Optional[int] = None
    patient_name: str = "Patient Anonyme"


class DiagnosticEngine:
    """Performs explainable semantic diagnostic reasoning using the OWL ontology."""

    def __init__(self, manager: OntologyManager):
        self.om = manager

    def _expand_symptoms_with_ancestors(self, symptoms: List[str]) -> Set[str]:
        expanded = set(symptoms)
        for s in symptoms:
            cls = self.om.onto[s]
            if cls:
                for anc in cls.ancestors():
                    if anc.name not in {"Thing", "Symptom", "UpperAirwaySymptom", "LowerAirwaySymptom", "SystemicSymptom"}:
                        expanded.add(anc.name)
        return expanded

    def _infer_vitals_symptoms_and_risks(self, inp: PatientInput) -> tuple[List[str], List[str], List[str]]:
        """Apply simple clinical threshold rules to enrich OWL facts."""
        extra_symptoms: List[str] = []
        extra_risks: List[str] = []
        trace: List[str] = []

        if inp.temperature is not None:
            if inp.temperature >= 38.5 and "HighFever" not in inp.symptoms:
                extra_symptoms.append("HighFever")
                trace.append(f"Règle vitale : Température {inp.temperature}°C >= 38.5°C -> inférence du symptôme `HighFever`.")
            elif 37.8 <= inp.temperature < 38.5 and "MildFever" not in inp.symptoms and "HighFever" not in inp.symptoms:
                extra_symptoms.append("MildFever")
                trace.append(f"Règle vitale : Température {inp.temperature}°C (37.8–38.4°C) -> inférence du symptôme `MildFever`.")

        if inp.age is not None:
            if inp.age >= 65 and "ElderlyAge" not in inp.risk_factors:
                extra_risks.append("ElderlyAge")
                trace.append(f"Règle démographique : Âge {inp.age} ans >= 65 -> inférence du facteur de risque `ElderlyAge`.")
            elif inp.age <= 14 and "Childhood" not in inp.risk_factors:
                extra_risks.append("Childhood")
                trace.append(f"Règle démographique : Âge {inp.age} ans <= 14 -> inférence du facteur de risque `Childhood`.")

        if inp.spo2 is not None and inp.spo2 <= 93:
            if "Dyspnea" not in inp.symptoms:
                extra_symptoms.append("Dyspnea")
            trace.append(f"Alerte hypoxémie : SpO2 = {inp.spo2}% (<= 93%) -> classement critique `UrgentTriagePatient`.")

        return extra_symptoms, extra_risks, trace

    def _score_disease(
        self,
        disease: DiseaseProfile,
        patient_symptoms_raw: Set[str],
        patient_symptoms_expanded: Set[str],
        patient_risks: Set[str],
    ) -> Dict[str, Any]:
        # Match symptoms directly or via OWL taxonomic subsumption
        matched_symptoms: List[str] = []
        symptom_score = 0.0
        total_possible_symptom_weight = 0.0

        for ds in disease.symptoms:
            w = SYMPTOM_SPECIFICITY_WEIGHTS.get(ds, 1.0)
            total_possible_symptom_weight += w
            # Exact match or patient has subclass of ds (e.g. DryCough matches Cough)
            ds_cls = self.om.onto[ds]
            ds_descendants = {c.name for c in ds_cls.descendants()} if ds_cls else {ds}
            if ds in patient_symptoms_expanded or (patient_symptoms_raw & ds_descendants):
                matched_symptoms.append(ds)
                symptom_score += w

        if total_possible_symptom_weight == 0:
            sym_ratio = 0.0
        else:
            sym_ratio = symptom_score / total_possible_symptom_weight

        # Precision bonus: fraction of patient's reported symptoms explained by this disease
        explained_count = 0
        for ps in patient_symptoms_raw:
            ps_cls = self.om.onto[ps]
            ps_anc = {a.name for a in ps_cls.ancestors()} if ps_cls else {ps}
            if ps in disease.symptoms or any(ds in ps_anc for ds in disease.symptoms):
                explained_count += 1
        patient_coverage = explained_count / max(len(patient_symptoms_raw), 1)

        # Risk factor alignment
        matched_risks = [rf for rf in disease.risk_factors if rf in patient_risks]
        risk_bonus = min(0.18, 0.06 * len(matched_risks))

        # Combined semantic diagnostic score (0 to 100)
        raw_confidence = (0.60 * sym_ratio + 0.40 * patient_coverage) * 0.85 + risk_bonus
        confidence = round(min(99.0, max(0.0, raw_confidence * 100.0)), 1)

        return {
            "disease": disease.name,
            "label_fr": disease.label_fr,
            "label_en": disease.label_en,
            "snomed_code": disease.snomed_code,
            "icd10_code": disease.icd10_code,
            "confidence": confidence,
            "matched_symptoms": matched_symptoms,
            "matched_symptoms_fr": [self.om.concepts[s].label_fr for s in matched_symptoms if s in self.om.concepts],
            "missing_symptoms": [s for s in disease.symptoms if s not in matched_symptoms],
            "matched_risks": matched_risks,
            "matched_risks_fr": [self.om.concepts[r].label_fr for r in matched_risks if r in self.om.concepts],
            "inferred_types": disease.inferred_types,
            "direct_organs": disease.direct_organs,
            "inferred_organs": disease.inferred_organs,
            "inferred_organs_fr": [self.om.concepts[o].label_fr for o in disease.inferred_organs if o in self.om.concepts],
            "pathogens": disease.pathogens,
            "pathogens_fr": [self.om.concepts[p].label_fr for p in disease.pathogens if p in self.om.concepts],
            "medications": disease.medications,
            "severity_level": disease.severity_level,
            "is_contagious": disease.is_contagious,
            "typical_duration_days": disease.typical_duration_days,
            "clinical_guideline": disease.clinical_guideline,
        }

    def _matched_relieved_symptoms(self, med_name: str, patient_sym_set: Set[str]) -> List[str]:
        """Return symptoms targeted by `treatsSymptom` that match the patient's symptoms (incl. OWL subsumption)."""
        targets = self.om.medication_symptom_relief.get(med_name, [])
        if not targets:
            return []
        matched: List[str] = []
        for ps in sorted(patient_sym_set):
            ps_cls = self.om.onto[ps]
            ps_anc = {a.name for a in ps_cls.ancestors()} if ps_cls else {ps}
            if any(t == ps or t in ps_anc for t in targets):
                matched.append(ps)
        return matched

    def diagnose(self, inp: PatientInput) -> Dict[str, Any]:
        extra_sym, extra_risk, trace = self._infer_vitals_symptoms_and_risks(inp)
        all_symptoms = sorted(set(inp.symptoms) | set(extra_sym))
        all_risks = sorted(set(inp.risk_factors) | set(extra_risk))

        expanded_symptoms = self._expand_symptoms_with_ancestors(all_symptoms)
        patient_sym_set = set(all_symptoms)
        patient_risk_set = set(all_risks)

        # OWL EquivalentClass classification
        inferred_triage_classes = self.om._classify_patient_owl(expanded_symptoms)
        for tc in inferred_triage_classes:
            tc_label = self.om.concepts[tc].label_fr if tc in self.om.concepts else tc
            trace.append(f"Classification OWL EquivalentClass : Patient classé comme `{tc}` ({tc_label}).")

        # Triage Urgency Determination
        is_hypoxemic = inp.spo2 is not None and inp.spo2 <= 93
        if "UrgentTriagePatient" in inferred_triage_classes or is_hypoxemic:
            triage_level = "URGENT"
            triage_reason = "Présence de signes de gravité respiratoire (Dyspnée, Douleur thoracique, Forte fièvre ou SpO2 <= 93%)."
        elif len(all_symptoms) >= 3 or "MildFever" in all_symptoms:
            triage_level = "MODÉRÉ"
            triage_reason = "Tableau clinique multi-symptomatique sans détresse respiratoire aiguë."
        else:
            triage_level = "FAIBLE"
            triage_reason = "Symptomatologie légère des voies aériennes."

        # Score all diseases
        scored: List[Dict[str, Any]] = []
        for disease in self.om.diseases.values():
            res = self._score_disease(disease, patient_sym_set, expanded_symptoms, patient_risk_set)
            if res["matched_symptoms"]:
                scored.append(res)

        scored.sort(key=lambda x: x["confidence"], reverse=True)
        top_diagnoses = scored[:5]

        # Reasoning trace for top diagnosis
        recommended_meds: List[Dict[str, Any]] = []
        blocked_meds: List[Dict[str, Any]] = []
        stewardship_note = None

        if top_diagnoses:
            best = top_diagnoses[0]
            trace.append(
                f"Hypothèse principale : `{best['disease']}` ({best['label_fr']}, SNOMED {best['snomed_code']}) "
                f"avec un score sémantique de {best['confidence']}%."
            )
            inferred_only_organs = [o for o in best["inferred_organs"] if o not in best["direct_organs"]]
            if inferred_only_organs:
                trace.append(
                    f"Propagation méréologique (`affects o partOf -> affects`) : "
                    f"l'atteinte de {', '.join(best['direct_organs'])} infère l'atteinte de {', '.join(inferred_only_organs)}."
                )

            if "ViralRespiratoryDisease" in best["inferred_types"] and "BacterialRespiratoryDisease" not in best["inferred_types"]:
                stewardship_note = (
                    "Bon usage des antibiotiques : la pathologie principale est classée `ViralRespiratoryDisease` ; "
                    "une antibiothérapie probabiliste n'est pas indiquée en première intention."
                )
                trace.append(stewardship_note)

            if best.get("is_contagious"):
                trace.append(
                    f"Mesure d'hygiène (`isContagious = true`) : pathologie contagieuse "
                    f"(durée typique : {best.get('typical_duration_days')} jours) ; isolement / gestes barrières recommandés."
                )
            elif best.get("typical_duration_days") is not None:
                trace.append(
                    f"Profil évolutif (`isContagious = false`) : pathologie non contagieuse "
                    f"(durée typique : {best.get('typical_duration_days')} jours, gravité de base : {best.get('severity_level')})."
                )
            if best.get("clinical_guideline"):
                trace.append(f"Recommandation clinique (`clinicalGuideline`) : {best['clinical_guideline']}")

            # Evaluate candidate medications for top diagnosis (with treatsSymptom & requiresPrescription)
            for med_name in best["medications"]:
                med_info = self.om.concepts.get(med_name)
                contras = self.om.medication_contraindications.get(med_name, [])
                active_contras = [c for c in contras if c in patient_risk_set]
                relieved_targets = self.om.medication_symptom_relief.get(med_name, [])
                relieved_patient = self._matched_relieved_symptoms(med_name, patient_sym_set)
                requires_rx = self.om.medication_requires_prescription.get(med_name)
                role = (
                    "Traitement symptomatique (treatsSymptom)"
                    if relieved_targets
                    else "Traitement étiologique / de fond"
                )
                if active_contras:
                    blocked_meds.append({
                        "name": med_name,
                        "label_fr": med_info.label_fr if med_info else med_name,
                        "snomed_code": med_info.snomed_code if med_info else None,
                        "requires_prescription": requires_rx,
                        "relieved_symptoms": relieved_patient,
                        "relieved_symptoms_fr": [self.om.concepts[s].label_fr for s in relieved_patient if s in self.om.concepts],
                        "reason": f"Contre-indiqué avec : {', '.join(self.om.concepts[c].label_fr for c in active_contras if c in self.om.concepts)}",
                    })
                    trace.append(f"Alerte sécurité médicamenteuse : `{med_name}` écarté (contre-indication : {', '.join(active_contras)}).")
                else:
                    recommended_meds.append({
                        "name": med_name,
                        "label_fr": med_info.label_fr if med_info else med_name,
                        "snomed_code": med_info.snomed_code if med_info else None,
                        "requires_prescription": requires_rx,
                        "relieved_symptoms": relieved_patient,
                        "relieved_symptoms_fr": [self.om.concepts[s].label_fr for s in relieved_patient if s in self.om.concepts],
                        "role": role,
                    })
                    if relieved_patient:
                        relief_labels = ", ".join(self.om.concepts[s].label_fr for s in relieved_patient if s in self.om.concepts)
                        trace.append(f"Soulagement symptomatique (`treatsSymptom`) : `{med_name}` cible {relief_labels}.")

            recommended_meds.sort(key=lambda m: (len(m["relieved_symptoms"]), 1 if m["requires_prescription"] else 0), reverse=True)

        owl_patient_assertions = {
            "diagnosedWith": top_diagnoses[0]["disease"] if top_diagnoses else None,
            "prescribedMedication": [m["name"] for m in recommended_meds],
            "severityLevel": triage_level,
        }

        return {
            "patient_name": inp.patient_name,
            "age": inp.age,
            "temperature": inp.temperature,
            "spo2": inp.spo2,
            "input_symptoms": all_symptoms,
            "input_symptoms_fr": [self.om.concepts[s].label_fr for s in all_symptoms if s in self.om.concepts],
            "input_risk_factors": all_risks,
            "input_risk_factors_fr": [self.om.concepts[r].label_fr for r in all_risks if r in self.om.concepts],
            "inferred_triage_classes": inferred_triage_classes,
            "triage_level": triage_level,
            "triage_reason": triage_reason,
            "differential_diagnoses": top_diagnoses,
            "recommended_medications": recommended_meds,
            "contraindicated_medications": blocked_meds,
            "owl_patient_assertions": owl_patient_assertions,
            "stewardship_note": stewardship_note,
            "reasoning_trace": trace,
        }
