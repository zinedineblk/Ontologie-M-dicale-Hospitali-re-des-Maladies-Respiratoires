"""
Build script for the SNOMED CT-inspired Hospital Medical Ontology
for Respiratory Diseases (RespiratoryDiseases.owl).

Preserves all original classes and properties started by the user and
expands the ontology into a complete OWL 2 DL model covering:
- Diseases (Upper/Lower/Chronic respiratory diseases + Defined OWL classes)
- Symptoms (Upper airway, Lower airway, Systemic)
- Medications (Antibiotics, Bronchodilators, Corticosteroids, Antipyretics, etc.)
- Anatomical Structures (with transitive partOf mereology & property chain)
- Pathogens (Viruses & Bacteria)
- Risk Factors (Demographic, Environmental, Clinical)
- Hospital Context (Patients, Triage Defined Classes, Prescriptions)
"""

from pathlib import Path
from owlready2 import (
    get_ontology,
    Thing,
    ObjectProperty,
    DataProperty,
    AnnotationProperty,
    TransitiveProperty,
    AllDisjoint,
    locstr,
    PropertyChain,
)
from rdflib import Graph

BASE_IRI = "http://www.semanticweb.org/medical/ontologies/2026/respiratory-diseases"
ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_OWL = ROOT_DIR / "RespiratoryDiseases.owl"


def build_ontology() -> Path:
    onto = get_ontology(BASE_IRI)

    with onto:
        # ------------------------------------------------------------------
        # Annotation Properties (SNOMED CT & ICD-10 inspiration)
        # ------------------------------------------------------------------
        class snomedCode(AnnotationProperty):
            pass

        class icd10Code(AnnotationProperty):
            pass

        class clinicalGuideline(AnnotationProperty):
            pass

        # ------------------------------------------------------------------
        # Top-Level SNOMED-Inspired Classes
        # ------------------------------------------------------------------
        class Disease(Thing):
            label = [locstr("Disease", "en"), locstr("Maladie", "fr")]
            comment = [locstr("Clinical disorder affecting anatomical structures (SNOMED CT Disorder hierarchy).", "en")]
            snomedCode = ["64572001"]

        class Symptom(Thing):
            label = [locstr("Symptom", "en"), locstr("Symptôme", "fr")]
            comment = [locstr("Observable clinical finding reported by or observed in a patient (SNOMED CT Finding hierarchy).", "en")]
            snomedCode = ["418799008"]

        class Medication(Thing):
            label = [locstr("Medication", "en"), locstr("Médicament", "fr")]
            comment = [locstr("Pharmaceutical substance or product used to treat diseases or relieve symptoms.", "en")]
            snomedCode = ["410942007"]

        class AnatomicalStructure(Thing):
            label = [locstr("Anatomical Structure", "en"), locstr("Structure anatomique / Organe", "fr")]
            comment = [locstr("Body structure or organ of the respiratory system (SNOMED CT Body Structure).", "en")]
            snomedCode = ["123037004"]

        class Pathogen(Thing):
            label = [locstr("Pathogen", "en"), locstr("Agent pathogène", "fr")]
            comment = [locstr("Infectious biological agent causing disease (SNOMED CT Organism).", "en")]
            snomedCode = ["410607006"]

        class RiskFactor(Thing):
            label = [locstr("Risk Factor", "en"), locstr("Facteur de risque", "fr")]
            comment = [locstr("Demographic, environmental, or clinical predisposition increasing disease likelihood.", "en")]
            snomedCode = ["281694009"]

        class Patient(Thing):
            label = [locstr("Patient", "en"), locstr("Patient", "fr")]
            comment = [locstr("Hospital patient evaluated during a respiratory clinical consultation.", "en")]
            snomedCode = ["116154003"]

        AllDisjoint([Disease, Symptom, Medication, AnatomicalStructure, Pathogen, RiskFactor, Patient])

        # ------------------------------------------------------------------
        # Object Properties
        # ------------------------------------------------------------------
        class hasSymptom(ObjectProperty):
            domain = [Disease]
            range = [Symptom]
            label = [locstr("has symptom", "en"), locstr("a pour symptôme", "fr")]

        class isSymptomOf(ObjectProperty):
            domain = [Symptom]
            range = [Disease]
            inverse_property = hasSymptom
            label = [locstr("is symptom of", "en"), locstr("est un symptôme de", "fr")]

        class affects(ObjectProperty):
            domain = [Disease]
            range = [AnatomicalStructure]
            label = [locstr("affects", "en"), locstr("affecte l'organe", "fr")]

        class affectedBy(ObjectProperty):
            domain = [AnatomicalStructure]
            range = [Disease]
            inverse_property = affects
            label = [locstr("affected by", "en"), locstr("est affecté par", "fr")]

        class causedBy(ObjectProperty):
            domain = [Disease]
            range = [Pathogen]
            label = [locstr("caused by", "en"), locstr("causée par", "fr")]

        class causes(ObjectProperty):
            domain = [Pathogen]
            range = [Disease]
            inverse_property = causedBy
            label = [locstr("causes", "en"), locstr("provoque", "fr")]

        class hasRiskFactor(ObjectProperty):
            domain = [Disease]
            range = [RiskFactor]
            label = [locstr("has risk factor", "en"), locstr("a pour facteur de risque", "fr")]

        class treatedBy(ObjectProperty):
            domain = [Disease]
            range = [Medication]
            label = [locstr("treated by", "en"), locstr("traitée par", "fr")]

        class treats(ObjectProperty):
            domain = [Medication]
            range = [Disease]
            inverse_property = treatedBy
            label = [locstr("treats", "en"), locstr("traite", "fr")]

        class treatsSymptom(ObjectProperty):
            domain = [Medication]
            range = [Symptom]
            label = [locstr("treats symptom", "en"), locstr("soulage le symptôme", "fr")]

        class contraindicatedFor(ObjectProperty):
            domain = [Medication]
            range = [RiskFactor | Disease]
            label = [locstr("contraindicated for", "en"), locstr("contre-indiqué pour", "fr")]

        class partOf(ObjectProperty, TransitiveProperty):
            domain = [AnatomicalStructure]
            range = [AnatomicalStructure]
            label = [locstr("part of", "en"), locstr("fait partie de", "fr")]

        class hasPart(ObjectProperty, TransitiveProperty):
            domain = [AnatomicalStructure]
            range = [AnatomicalStructure]
            inverse_property = partOf
            label = [locstr("has part", "en"), locstr("contient", "fr")]

        # Patient / Hospital Properties
        class presentsSymptom(ObjectProperty):
            domain = [Patient]
            range = [Symptom]
            label = [locstr("presents symptom", "en"), locstr("présente le symptôme", "fr")]

        class hasRiskProfile(ObjectProperty):
            domain = [Patient]
            range = [RiskFactor]
            label = [locstr("has risk profile", "en"), locstr("présente le facteur de risque", "fr")]

        class diagnosedWith(ObjectProperty):
            domain = [Patient]
            range = [Disease]
            label = [locstr("diagnosed with", "en"), locstr("diagnostiqué avec", "fr")]

        class prescribedMedication(ObjectProperty):
            domain = [Patient]
            range = [Medication]
            label = [locstr("prescribed medication", "en"), locstr("médicament prescrit", "fr")]

        # ------------------------------------------------------------------
        # Data Properties
        # ------------------------------------------------------------------
        class severityLevel(DataProperty):
            domain = [Disease | Patient]
            range = [str]
            label = [locstr("severity level", "en"), locstr("niveau de gravité", "fr")]

        class isContagious(DataProperty):
            domain = [Disease]
            range = [bool]
            label = [locstr("is contagious", "en"), locstr("est contagieuse", "fr")]

        class requiresPrescription(DataProperty):
            domain = [Medication]
            range = [bool]
            label = [locstr("requires prescription", "en"), locstr("nécessite une ordonnance", "fr")]

        class typicalDurationDays(DataProperty):
            domain = [Disease]
            range = [int]
            label = [locstr("typical duration (days)", "en"), locstr("durée typique (jours)", "fr")]

        class patientAge(DataProperty):
            domain = [Patient]
            range = [int]
            label = [locstr("patient age", "en"), locstr("âge du patient", "fr")]

        class patientName(DataProperty):
            domain = [Patient]
            range = [str]
            label = [locstr("patient name", "en"), locstr("nom du patient", "fr")]

        class bodyTemperature(DataProperty):
            domain = [Patient]
            range = [float]
            label = [locstr("body temperature (°C)", "en"), locstr("température corporelle (°C)", "fr")]

        class oxygenSaturation(DataProperty):
            domain = [Patient]
            range = [int]
            label = [locstr("SpO2 (%)", "en"), locstr("saturation en oxygène (%)", "fr")]

        # ------------------------------------------------------------------
        # Anatomical Structures (Organs) - preserving user's 3 + expanding
        # ------------------------------------------------------------------
        class RespiratorySystem(AnatomicalStructure):
            label = [locstr("Respiratory System", "en"), locstr("Système respiratoire", "fr")]
            snomedCode = ["20139000"]

        class UpperRespiratoryTract(AnatomicalStructure):
            is_a = [AnatomicalStructure, partOf.some(RespiratorySystem)]
            label = [locstr("Upper Respiratory Tract", "en"), locstr("Voies respiratoires supérieures", "fr")]
            snomedCode = ["40240009"]

        class LowerRespiratoryTract(AnatomicalStructure):
            is_a = [AnatomicalStructure, partOf.some(RespiratorySystem)]
            label = [locstr("Lower Respiratory Tract", "en"), locstr("Voies respiratoires inférieures", "fr")]
            snomedCode = ["44567001"]

        # Upper tract organs (including user's NasalCavity, NasalMucosa, Nasopharynx)
        class NasalCavity(UpperRespiratoryTract):
            is_a = [partOf.some(UpperRespiratoryTract)]
            label = [locstr("Nasal Cavity", "en"), locstr("Cavité nasale", "fr")]
            snomedCode = ["279549004"]

        class NasalMucosa(UpperRespiratoryTract):
            is_a = [partOf.some(NasalCavity)]
            label = [locstr("Nasal Mucosa", "en"), locstr("Muqueuse nasale", "fr")]
            snomedCode = ["52612000"]

        class Nasopharynx(UpperRespiratoryTract):
            is_a = [partOf.some(UpperRespiratoryTract)]
            label = [locstr("Nasopharynx", "en"), locstr("Nasopharynx", "fr")]
            snomedCode = ["71836000"]

        class Pharynx(UpperRespiratoryTract):
            is_a = [partOf.some(UpperRespiratoryTract)]
            label = [locstr("Pharynx", "en"), locstr("Pharynx / Gorge", "fr")]
            snomedCode = ["54066008"]

        class ParanasalSinuses(UpperRespiratoryTract):
            is_a = [partOf.some(UpperRespiratoryTract)]
            label = [locstr("Paranasal Sinuses", "en"), locstr("Sinus paranasaux", "fr")]
            snomedCode = ["2095001"]

        class Larynx(UpperRespiratoryTract):
            is_a = [partOf.some(UpperRespiratoryTract)]
            label = [locstr("Larynx", "en"), locstr("Larynx", "fr")]
            snomedCode = ["4596009"]

        # Lower tract organs
        class Trachea(LowerRespiratoryTract):
            is_a = [partOf.some(LowerRespiratoryTract)]
            label = [locstr("Trachea", "en"), locstr("Trachée", "fr")]
            snomedCode = ["85567004"]

        class Lungs(LowerRespiratoryTract):
            is_a = [partOf.some(LowerRespiratoryTract)]
            label = [locstr("Lungs", "en"), locstr("Poumons", "fr")]
            snomedCode = ["39607008"]

        class Bronchi(LowerRespiratoryTract):
            is_a = [partOf.some(Lungs)]
            label = [locstr("Bronchi", "en"), locstr("Bronches", "fr")]
            snomedCode = ["955009"]

        class Bronchioles(LowerRespiratoryTract):
            is_a = [partOf.some(Bronchi)]
            label = [locstr("Bronchioles", "en"), locstr("Bronchioles", "fr")]
            snomedCode = ["27907000"]

        class Alveoli(LowerRespiratoryTract):
            is_a = [partOf.some(Lungs)]
            label = [locstr("Alveoli", "en"), locstr("Alvéoles pulmonaires", "fr")]
            snomedCode = ["361364000"]

        class Pleura(LowerRespiratoryTract):
            is_a = [partOf.some(Lungs)]
            label = [locstr("Pleura", "en"), locstr("Plèvre", "fr")]
            snomedCode = ["3120008"]

        # ------------------------------------------------------------------
        # Symptoms - preserving all 8 user symptoms + clinical expansion
        # ------------------------------------------------------------------
        class UpperAirwaySymptom(Symptom):
            label = [locstr("Upper Airway Symptom", "en"), locstr("Symptôme des voies hautes", "fr")]

        class LowerAirwaySymptom(Symptom):
            label = [locstr("Lower Airway Symptom", "en"), locstr("Symptôme des voies basses", "fr")]

        class SystemicSymptom(Symptom):
            label = [locstr("Systemic Symptom", "en"), locstr("Symptôme général / systémique", "fr")]

        # User's original symptoms (properly classified)
        class NasalCongestion(UpperAirwaySymptom):
            label = [locstr("Nasal Congestion", "en"), locstr("Congestion nasale", "fr")]
            snomedCode = ["68235000"]

        class RunnyNose(UpperAirwaySymptom):
            label = [locstr("Runny Nose (Rhinorrhea)", "en"), locstr("Nez qui coule (Rhinorrhée)", "fr")]
            snomedCode = ["64531003"]

        class Sneezing(UpperAirwaySymptom):
            label = [locstr("Sneezing", "en"), locstr("Éternuements", "fr")]
            snomedCode = ["76067001"]

        class SoreThroat(UpperAirwaySymptom):
            label = [locstr("Sore Throat", "en"), locstr("Mal de gorge", "fr")]
            snomedCode = ["162388002"]

        class FacialPain(UpperAirwaySymptom):
            label = [locstr("Facial / Sinus Pain", "en"), locstr("Douleur faciale / sinusienne", "fr")]
            snomedCode = ["95668009"]

        class Anosmia(UpperAirwaySymptom):
            label = [locstr("Loss of Smell (Anosmia)", "en"), locstr("Perte d'odorat (Anosmie)", "fr")]
            snomedCode = ["44169009"]

        class Cough(LowerAirwaySymptom):
            label = [locstr("Cough", "en"), locstr("Toux", "fr")]
            snomedCode = ["49727002"]

        class DryCough(Cough):
            label = [locstr("Dry Cough", "en"), locstr("Toux sèche", "fr")]
            snomedCode = ["11833005"]

        class ProductiveCough(Cough):
            label = [locstr("Productive Cough", "en"), locstr("Toux grasse / productive", "fr")]
            snomedCode = ["28743005"]

        class Dyspnea(LowerAirwaySymptom):
            label = [locstr("Shortness of Breath (Dyspnea)", "en"), locstr("Essoufflement (Dyspnée)", "fr")]
            snomedCode = ["267036007"]

        class Wheezing(LowerAirwaySymptom):
            label = [locstr("Wheezing", "en"), locstr("Sifflement respiratoire (Wheezing)", "fr")]
            snomedCode = ["56018004"]

        class ChestPain(LowerAirwaySymptom):
            label = [locstr("Chest Pain", "en"), locstr("Douleur thoracique", "fr")]
            snomedCode = ["29857009"]

        class Fever(SystemicSymptom):
            label = [locstr("Fever", "en"), locstr("Fièvre", "fr")]
            snomedCode = ["386661006"]

        class MildFever(Fever):
            label = [locstr("Mild Fever (37.8-38.4°C)", "en"), locstr("Fièvre modérée (37.8-38.4°C)", "fr")]
            snomedCode = ["386661006"]

        class HighFever(Fever):
            label = [locstr("High Fever (>= 38.5°C)", "en"), locstr("Forte fièvre (>= 38.5°C)", "fr")]
            snomedCode = ["386661006"]

        class Fatigue(SystemicSymptom):
            label = [locstr("Fatigue", "en"), locstr("Fatigue / Asthénie", "fr")]
            snomedCode = ["84229001"]

        class Headache(SystemicSymptom):
            label = [locstr("Headache", "en"), locstr("Céphalée / Mal de tête", "fr")]
            snomedCode = ["25064002"]

        class Myalgia(SystemicSymptom):
            label = [locstr("Muscle Pain (Myalgia)", "en"), locstr("Courbatures (Myalgies)", "fr")]
            snomedCode = ["68962001"]

        class Chills(SystemicSymptom):
            label = [locstr("Chills", "en"), locstr("Frissons", "fr")]
            snomedCode = ["43724002"]

        # ------------------------------------------------------------------
        # Pathogens - preserving all 4 user viruses + expanding
        # ------------------------------------------------------------------
        class Virus(Pathogen):
            label = [locstr("Virus", "en"), locstr("Virus", "fr")]
            snomedCode = ["49872002"]

        class Bacteria(Pathogen):
            label = [locstr("Bacteria", "en"), locstr("Bactérie", "fr")]
            snomedCode = ["409822003"]

        class Rhinovirus(Virus):
            label = [locstr("Rhinovirus", "en"), locstr("Rhinovirus", "fr")]
            snomedCode = ["71248009"]

        class Adenovirus(Virus):
            label = [locstr("Adenovirus", "en"), locstr("Adénovirus", "fr")]
            snomedCode = ["73486008"]

        class RespiratorySyncytialVirus(Virus):
            label = [locstr("Respiratory Syncytial Virus (RSV)", "en"), locstr("Virus respiratoire syncytial (VRS)", "fr")]
            snomedCode = ["64151009"]

        class SeasonalCoronavirus(Virus):
            label = [locstr("Seasonal Coronavirus", "en"), locstr("Coronavirus saisonnier", "fr")]
            snomedCode = ["243606008"]

        class InfluenzaVirus(Virus):
            label = [locstr("Influenza Virus", "en"), locstr("Virus de la grippe (Influenza)", "fr")]
            snomedCode = ["407479009"]

        class SARS_CoV_2(Virus):
            label = [locstr("SARS-CoV-2", "en"), locstr("SARS-CoV-2 (COVID-19)", "fr")]
            snomedCode = ["840533007"]

        class StreptococcusPneumoniae(Bacteria):
            label = [locstr("Streptococcus pneumoniae", "en"), locstr("Pneumocoque (Streptococcus pneumoniae)", "fr")]
            snomedCode = ["9861002"]

        class StreptococcusPyogenes(Bacteria):
            label = [locstr("Streptococcus pyogenes", "en"), locstr("Streptocoque du groupe A", "fr")]
            snomedCode = ["80166006"]

        class HaemophilusInfluenzae(Bacteria):
            label = [locstr("Haemophilus influenzae", "en"), locstr("Haemophilus influenzae", "fr")]
            snomedCode = ["44470000"]

        AllDisjoint([Virus, Bacteria])

        # ------------------------------------------------------------------
        # Risk Factors - preserving all 4 user risk factors + expanding
        # ------------------------------------------------------------------
        class Childhood(RiskFactor):
            label = [locstr("Childhood", "en"), locstr("Enfance", "fr")]

        class ElderlyAge(RiskFactor):
            label = [locstr("Elderly Age (> 65 years)", "en"), locstr("Âge avancé (> 65 ans)", "fr")]

        class CloseContactWithInfectedPerson(RiskFactor):
            label = [locstr("Close Contact with Infected Person", "en"), locstr("Contact étroit avec une personne infectée", "fr")]

        class CrowdedEnvironments(RiskFactor):
            label = [locstr("Crowded Environments", "en"), locstr("Environnements confinés / foule", "fr")]

        class WeakenedImmuneSystem(RiskFactor):
            label = [locstr("Weakened Immune System", "en"), locstr("Système immunitaire affaibli (Immunodépression)", "fr")]

        class Smoking(RiskFactor):
            label = [locstr("Smoking", "en"), locstr("Tabagisme", "fr")]
            snomedCode = ["77176002"]

        class AirPollution(RiskFactor):
            label = [locstr("Air Pollution Exposure", "en"), locstr("Exposition à la pollution atmosphérique", "fr")]

        class AllergenExposure(RiskFactor):
            label = [locstr("Allergen Exposure", "en"), locstr("Exposition aux allergènes (pollen, acariens)", "fr")]

        class PenicillinAllergy(RiskFactor):
            label = [locstr("Penicillin Allergy", "en"), locstr("Allergie à la pénicilline", "fr")]
            snomedCode = ["91936005"]

        class PepticUlcerHistory(RiskFactor):
            label = [locstr("Peptic Ulcer / Gastric History", "en"), locstr("Antécédent d'ulcère gastrique", "fr")]

        # ------------------------------------------------------------------
        # Medications (Drugs)
        # ------------------------------------------------------------------
        class Antibiotic(Medication):
            label = [locstr("Antibiotic", "en"), locstr("Antibiotique", "fr")]

        class Bronchodilator(Medication):
            label = [locstr("Bronchodilator", "en"), locstr("Bronchodilatateur", "fr")]

        class Corticosteroid(Medication):
            label = [locstr("Corticosteroid", "en"), locstr("Corticoïde", "fr")]

        class AnalgesicAntipyretic(Medication):
            label = [locstr("Analgesic / Antipyretic", "en"), locstr("Antalgique / Antipyrétique", "fr")]

        class Antiviral(Medication):
            label = [locstr("Antiviral", "en"), locstr("Antiviral", "fr")]

        class Antihistamine(Medication):
            label = [locstr("Antihistamine", "en"), locstr("Antihistaminique", "fr")]

        class Mucolytic(Medication):
            label = [locstr("Mucolytic", "en"), locstr("Mucolytique / Fluidifiant bronchique", "fr")]

        class Amoxicillin(Antibiotic):
            is_a = [
                contraindicatedFor.some(PenicillinAllergy),
                requiresPrescription.value(True),
            ]
            label = [locstr("Amoxicillin", "en"), locstr("Amoxicilline", "fr")]
            snomedCode = ["372687004"]

        class Azithromycin(Antibiotic):
            is_a = [requiresPrescription.value(True)]
            label = [locstr("Azithromycin", "en"), locstr("Azithromycine", "fr")]
            snomedCode = ["387531004"]

        class Salbutamol(Bronchodilator):
            is_a = [
                treatsSymptom.some(Wheezing),
                treatsSymptom.some(Dyspnea),
                requiresPrescription.value(True),
            ]
            label = [locstr("Salbutamol (Albuterol)", "en"), locstr("Salbutamol (Ventoline)", "fr")]
            snomedCode = ["372895004"]

        class Ipratropium(Bronchodilator):
            is_a = [
                treatsSymptom.some(Dyspnea),
                treatsSymptom.some(Wheezing),
                requiresPrescription.value(True),
            ]
            label = [locstr("Ipratropium Bromide", "en"), locstr("Bromure d'ipratropium", "fr")]
            snomedCode = ["372518007"]

        class Budesonide(Corticosteroid):
            is_a = [requiresPrescription.value(True)]
            label = [locstr("Budesonide (Inhaled)", "en"), locstr("Budésonide (Inhalé)", "fr")]
            snomedCode = ["387361006"]

        class Prednisolone(Corticosteroid):
            is_a = [
                contraindicatedFor.some(PepticUlcerHistory),
                requiresPrescription.value(True),
            ]
            label = [locstr("Prednisolone", "en"), locstr("Prednisolone", "fr")]
            snomedCode = ["116601002"]

        class Paracetamol(AnalgesicAntipyretic):
            is_a = [
                treatsSymptom.some(Fever),
                treatsSymptom.some(Headache),
                treatsSymptom.some(SoreThroat),
                treatsSymptom.some(Myalgia),
                requiresPrescription.value(False),
            ]
            label = [locstr("Paracetamol (Acetaminophen)", "en"), locstr("Paracétamol", "fr")]
            snomedCode = ["387517004"]

        class Ibuprofen(AnalgesicAntipyretic):
            is_a = [
                treatsSymptom.some(Fever),
                treatsSymptom.some(Headache),
                treatsSymptom.some(FacialPain),
                contraindicatedFor.some(PepticUlcerHistory),
                requiresPrescription.value(False),
            ]
            label = [locstr("Ibuprofen", "en"), locstr("Ibuprofène", "fr")]
            snomedCode = ["387207008"]

        class Oseltamivir(Antiviral):
            is_a = [requiresPrescription.value(True)]
            label = [locstr("Oseltamivir", "en"), locstr("Oseltamivir (Tamiflu)", "fr")]
            snomedCode = ["777006006"]

        class Cetirizine(Antihistamine):
            is_a = [
                treatsSymptom.some(Sneezing),
                treatsSymptom.some(RunnyNose),
                treatsSymptom.some(NasalCongestion),
                requiresPrescription.value(False),
            ]
            label = [locstr("Cetirizine", "en"), locstr("Cétirizine", "fr")]
            snomedCode = ["372523007"]

        class Acetylcysteine(Mucolytic):
            is_a = [
                treatsSymptom.some(ProductiveCough),
                requiresPrescription.value(False),
            ]
            label = [locstr("Acetylcysteine", "en"), locstr("Acétylcystéine", "fr")]
            snomedCode = ["387440002"]

        # ------------------------------------------------------------------
        # Respiratory Diseases Hierarchy + OWL Defined Reasoning Classes
        # ------------------------------------------------------------------
        class RespiratoryDisease(Disease):
            label = [locstr("Respiratory Disease", "en"), locstr("Maladie respiratoire", "fr")]
            snomedCode = ["50043002"]

        class UpperRespiratoryTractDisease(RespiratoryDisease):
            label = [locstr("Upper Respiratory Tract Disease", "en"), locstr("Maladie des voies respiratoires supérieures", "fr")]
            equivalent_to = [RespiratoryDisease & affects.some(UpperRespiratoryTract)]
            snomedCode = ["54150009"]

        class LowerRespiratoryTractDisease(RespiratoryDisease):
            label = [locstr("Lower Respiratory Tract Disease", "en"), locstr("Maladie des voies respiratoires inférieures", "fr")]
            equivalent_to = [RespiratoryDisease & affects.some(LowerRespiratoryTract)]
            snomedCode = ["50417007"]

        class ChronicRespiratoryDisease(RespiratoryDisease):
            label = [locstr("Chronic Respiratory Disease", "en"), locstr("Maladie respiratoire chronique", "fr")]

        # Defined Disease Categories for OWL DL Reasoner
        class InfectiousDisease(Disease):
            label = [locstr("Infectious Disease", "en"), locstr("Maladie infectieuse", "fr")]
            equivalent_to = [Disease & causedBy.some(Pathogen)]

        class ViralRespiratoryDisease(RespiratoryDisease):
            label = [locstr("Viral Respiratory Disease", "en"), locstr("Maladie respiratoire virale", "fr")]
            equivalent_to = [RespiratoryDisease & causedBy.some(Virus)]

        class BacterialRespiratoryDisease(RespiratoryDisease):
            label = [locstr("Bacterial Respiratory Disease", "en"), locstr("Maladie respiratoire bactérienne", "fr")]
            equivalent_to = [RespiratoryDisease & causedBy.some(Bacteria)]

        class SevereRespiratoryDisease(RespiratoryDisease):
            label = [locstr("Severe Respiratory Disease", "en"), locstr("Maladie respiratoire sévère", "fr")]
            equivalent_to = [RespiratoryDisease & hasSymptom.some(Dyspnea)]

        # 1. AcuteNasopharyngitis (Common Cold) - preserving user's starter axioms + expanding
        class AcuteNasopharyngitis(UpperRespiratoryTractDisease):
            label = [locstr("Acute Nasopharyngitis (Common Cold)", "en"), locstr("Rhinopharyngite aiguë (Rhume)", "fr")]
            snomedCode = ["82272006"]
            icd10Code = ["J00"]
            clinicalGuideline = [locstr(
                "Traitement symptomatique (repos, hydratation, antipyrétiques) ; antibiothérapie non recommandée (origine virale).",
                "fr",
            )]
            is_a = [
                severityLevel.value("MODÉRÉ"),
                isContagious.value(True),
                typicalDurationDays.value(7),
                affects.some(NasalCavity),
                affects.some(NasalMucosa),
                affects.some(Nasopharynx),
                causedBy.some(Rhinovirus),
                causedBy.some(Adenovirus),
                causedBy.some(SeasonalCoronavirus),
                causedBy.some(RespiratorySyncytialVirus),
                hasSymptom.some(RunnyNose),
                hasSymptom.some(NasalCongestion),
                hasSymptom.some(Sneezing),
                hasSymptom.some(SoreThroat),
                hasSymptom.some(MildFever),
                hasSymptom.some(Cough),
                hasSymptom.some(Headache),
                hasSymptom.some(Fatigue),
                hasRiskFactor.some(Childhood),
                hasRiskFactor.some(CloseContactWithInfectedPerson),
                hasRiskFactor.some(CrowdedEnvironments),
                hasRiskFactor.some(WeakenedImmuneSystem),
                treatedBy.some(Paracetamol),
                treatedBy.some(Cetirizine),
            ]

        # 2. AcuteSinusitis
        class AcuteSinusitis(UpperRespiratoryTractDisease):
            label = [locstr("Acute Sinusitis", "en"), locstr("Sinusite aiguë", "fr")]
            snomedCode = ["195653007"]
            icd10Code = ["J01"]
            clinicalGuideline = [locstr(
                "Antalgiques en première intention ; antibiothérapie réservée aux formes bactériennes persistantes (> 10 jours) ou sévères.",
                "fr",
            )]
            is_a = [
                severityLevel.value("MODÉRÉ"),
                isContagious.value(False),
                typicalDurationDays.value(10),
                affects.some(ParanasalSinuses),
                affects.some(NasalMucosa),
                causedBy.some(Rhinovirus),
                causedBy.some(StreptococcusPneumoniae),
                causedBy.some(HaemophilusInfluenzae),
                hasSymptom.some(FacialPain),
                hasSymptom.some(NasalCongestion),
                hasSymptom.some(Headache),
                hasSymptom.some(MildFever),
                hasSymptom.some(RunnyNose),
                hasRiskFactor.some(CrowdedEnvironments),
                hasRiskFactor.some(AllergenExposure),
                treatedBy.some(Paracetamol),
                treatedBy.some(Ibuprofen),
                treatedBy.some(Amoxicillin),
            ]

        # 3. AcutePharyngitis
        class AcutePharyngitis(UpperRespiratoryTractDisease):
            label = [locstr("Acute Pharyngitis (Strep / Viral Throat)", "en"), locstr("Pharyngite / Angine aiguë", "fr")]
            snomedCode = ["27321001"]
            icd10Code = ["J02"]
            clinicalGuideline = [locstr(
                "Test rapide streptocoque (TROD) recommandé ; amoxicilline si positif (azithromycine en cas d'allergie à la pénicilline).",
                "fr",
            )]
            is_a = [
                severityLevel.value("MODÉRÉ"),
                isContagious.value(True),
                typicalDurationDays.value(7),
                affects.some(Pharynx),
                affects.some(Larynx),
                causedBy.some(StreptococcusPyogenes),
                causedBy.some(Adenovirus),
                hasSymptom.some(SoreThroat),
                hasSymptom.some(HighFever),
                hasSymptom.some(Headache),
                hasSymptom.some(Fatigue),
                hasRiskFactor.some(Childhood),
                hasRiskFactor.some(CloseContactWithInfectedPerson),
                treatedBy.some(Amoxicillin),
                treatedBy.some(Azithromycin),
                treatedBy.some(Paracetamol),
            ]

        # 4. AcuteBronchitis
        class AcuteBronchitis(LowerRespiratoryTractDisease):
            label = [locstr("Acute Bronchitis", "en"), locstr("Bronchite aiguë", "fr")]
            snomedCode = ["10509002"]
            icd10Code = ["J20"]
            clinicalGuideline = [locstr(
                "Prise en charge symptomatique (hydratation, antipyrétiques, bronchodilatateur si sifflement) ; pas d'antibiotiques en première intention.",
                "fr",
            )]
            is_a = [
                severityLevel.value("MODÉRÉ"),
                isContagious.value(True),
                typicalDurationDays.value(14),
                affects.some(Bronchi),
                affects.some(Trachea),
                causedBy.some(Adenovirus),
                causedBy.some(InfluenzaVirus),
                causedBy.some(Rhinovirus),
                hasSymptom.some(ProductiveCough),
                hasSymptom.some(MildFever),
                hasSymptom.some(Fatigue),
                hasSymptom.some(Wheezing),
                hasSymptom.some(ChestPain),
                hasRiskFactor.some(Smoking),
                hasRiskFactor.some(AirPollution),
                hasRiskFactor.some(WeakenedImmuneSystem),
                treatedBy.some(Paracetamol),
                treatedBy.some(Acetylcysteine),
                treatedBy.some(Salbutamol),
            ]

        # 5. CommunityAcquiredPneumonia
        class CommunityAcquiredPneumonia(LowerRespiratoryTractDisease):
            label = [locstr("Community-Acquired Pneumonia", "en"), locstr("Pneumonie aiguë communautaire", "fr")]
            snomedCode = ["385093006"]
            icd10Code = ["J18"]
            clinicalGuideline = [locstr(
                "Évaluation de gravité (CURB-65 / SpO2) et antibiothérapie probabiliste précoce ciblant le pneumocoque (amoxicilline ou macrolide).",
                "fr",
            )]
            is_a = [
                severityLevel.value("URGENT"),
                isContagious.value(False),
                typicalDurationDays.value(14),
                affects.some(Alveoli),
                affects.some(Lungs),
                affects.some(Pleura),
                causedBy.some(StreptococcusPneumoniae),
                causedBy.some(HaemophilusInfluenzae),
                hasSymptom.some(HighFever),
                hasSymptom.some(ProductiveCough),
                hasSymptom.some(Dyspnea),
                hasSymptom.some(ChestPain),
                hasSymptom.some(Chills),
                hasSymptom.some(Fatigue),
                hasRiskFactor.some(ElderlyAge),
                hasRiskFactor.some(WeakenedImmuneSystem),
                hasRiskFactor.some(Smoking),
                treatedBy.some(Amoxicillin),
                treatedBy.some(Azithromycin),
                treatedBy.some(Paracetamol),
            ]

        # 6. ViralInfluenza
        class ViralInfluenza(LowerRespiratoryTractDisease):
            label = [locstr("Seasonal Influenza (Flu)", "en"), locstr("Grippe saisonnière", "fr")]
            snomedCode = ["6142004"]
            icd10Code = ["J10"]
            clinicalGuideline = [locstr(
                "Isolement, repos et antipyrétiques ; oseltamivir à envisager précocement (< 48 h) chez les patients à risque ou formes graves.",
                "fr",
            )]
            is_a = [
                severityLevel.value("MODÉRÉ"),
                isContagious.value(True),
                typicalDurationDays.value(7),
                affects.some(Trachea),
                affects.some(Bronchi),
                affects.some(Nasopharynx),
                causedBy.some(InfluenzaVirus),
                hasSymptom.some(HighFever),
                hasSymptom.some(Myalgia),
                hasSymptom.some(Fatigue),
                hasSymptom.some(DryCough),
                hasSymptom.some(Headache),
                hasSymptom.some(Chills),
                hasSymptom.some(SoreThroat),
                hasRiskFactor.some(CrowdedEnvironments),
                hasRiskFactor.some(CloseContactWithInfectedPerson),
                hasRiskFactor.some(ElderlyAge),
                treatedBy.some(Oseltamivir),
                treatedBy.some(Paracetamol),
            ]

        # 7. COVID19
        class COVID19(LowerRespiratoryTractDisease):
            label = [locstr("COVID-19", "en"), locstr("COVID-19 (Infection à SARS-CoV-2)", "fr")]
            snomedCode = ["1119302008"]
            icd10Code = ["U07.1"]
            clinicalGuideline = [locstr(
                "Isolement, surveillance SpO2 rapprochée, traitement symptomatique et corticothérapie uniquement en cas de forme sévère hypoxémiante.",
                "fr",
            )]
            is_a = [
                severityLevel.value("URGENT"),
                isContagious.value(True),
                typicalDurationDays.value(10),
                affects.some(Alveoli),
                affects.some(Lungs),
                affects.some(Nasopharynx),
                causedBy.some(SARS_CoV_2),
                hasSymptom.some(HighFever),
                hasSymptom.some(DryCough),
                hasSymptom.some(Anosmia),
                hasSymptom.some(Dyspnea),
                hasSymptom.some(Fatigue),
                hasSymptom.some(Myalgia),
                hasSymptom.some(Headache),
                hasRiskFactor.some(CloseContactWithInfectedPerson),
                hasRiskFactor.some(ElderlyAge),
                hasRiskFactor.some(WeakenedImmuneSystem),
                treatedBy.some(Paracetamol),
                treatedBy.some(Prednisolone),
            ]

        # 8. BronchialAsthma
        class BronchialAsthma(ChronicRespiratoryDisease):
            label = [locstr("Bronchial Asthma", "en"), locstr("Asthme bronchique", "fr")]
            snomedCode = ["195967001"]
            icd10Code = ["J45"]
            clinicalGuideline = [locstr(
                "Pathologie chronique : bronchodilatateur de secours (salbutamol) en crise aiguë, corticoïde inhalé de fond (budésonide) et éviction des allergènes.",
                "fr",
            )]
            is_a = [
                severityLevel.value("URGENT"),
                isContagious.value(False),
                typicalDurationDays.value(365),
                affects.some(Bronchi),
                affects.some(Bronchioles),
                hasSymptom.some(Wheezing),
                hasSymptom.some(Dyspnea),
                hasSymptom.some(DryCough),
                hasSymptom.some(ChestPain),
                hasRiskFactor.some(AllergenExposure),
                hasRiskFactor.some(Childhood),
                hasRiskFactor.some(AirPollution),
                treatedBy.some(Salbutamol),
                treatedBy.some(Budesonide),
                treatedBy.some(Prednisolone),
            ]

        # 9. COPD
        class COPD(ChronicRespiratoryDisease):
            label = [locstr("Chronic Obstructive Pulmonary Disease (COPD)", "en"), locstr("Bronchopneumopathie chronique obstructive (BPCO)", "fr")]
            snomedCode = ["13645005"]
            icd10Code = ["J44"]
            clinicalGuideline = [locstr(
                "Pathologie chronique : sevrage tabagique prioritaire, bronchodilatateurs inhalés (ipratropium/salbutamol) et corticoïde inhalé selon la sévérité.",
                "fr",
            )]
            is_a = [
                severityLevel.value("URGENT"),
                isContagious.value(False),
                typicalDurationDays.value(365),
                affects.some(Bronchi),
                affects.some(Bronchioles),
                affects.some(Alveoli),
                affects.some(Lungs),
                hasSymptom.some(Dyspnea),
                hasSymptom.some(ProductiveCough),
                hasSymptom.some(Wheezing),
                hasSymptom.some(Fatigue),
                hasRiskFactor.some(Smoking),
                hasRiskFactor.some(ElderlyAge),
                hasRiskFactor.some(AirPollution),
                treatedBy.some(Ipratropium),
                treatedBy.some(Salbutamol),
                treatedBy.some(Budesonide),
                treatedBy.some(Acetylcysteine),
            ]

        # 10. AllergicRhinitis
        class AllergicRhinitis(ChronicRespiratoryDisease):
            label = [locstr("Allergic Rhinitis", "en"), locstr("Rhinite allergique", "fr")]
            snomedCode = ["61582000"]
            icd10Code = ["J30"]
            clinicalGuideline = [locstr(
                "Éviction des allergènes, antihistaminique oral (cétirizine) et corticoïde intranasal (budésonide) en cas de gêne persistante.",
                "fr",
            )]
            is_a = [
                severityLevel.value("FAIBLE"),
                isContagious.value(False),
                typicalDurationDays.value(90),
                affects.some(NasalCavity),
                affects.some(NasalMucosa),
                hasSymptom.some(Sneezing),
                hasSymptom.some(RunnyNose),
                hasSymptom.some(NasalCongestion),
                hasSymptom.some(Fatigue),
                hasRiskFactor.some(AllergenExposure),
                hasRiskFactor.some(Childhood),
                treatedBy.some(Cetirizine),
                treatedBy.some(Budesonide),
            ]

        # ------------------------------------------------------------------
        # Defined Patient Triage Classes (Simple Diagnostic Reasoning in OWL DL)
        # ------------------------------------------------------------------
        class UrgentTriagePatient(Patient):
            label = [locstr("Urgent Triage Patient", "en"), locstr("Patient en urgence respiratoire", "fr")]
            equivalent_to = [Patient & (presentsSymptom.some(Dyspnea) | presentsSymptom.some(ChestPain) | presentsSymptom.some(HighFever))]

        class SuspectedBacterialPatient(Patient):
            label = [locstr("Suspected Bacterial Infection Patient", "en"), locstr("Patient suspect d'infection bactérienne", "fr")]
            equivalent_to = [Patient & presentsSymptom.some(HighFever) & presentsSymptom.some(ProductiveCough)]

        class SuspectedViralUpperPatient(Patient):
            label = [locstr("Suspected Viral Upper Airway Patient", "en"), locstr("Patient suspect d'infection virale haute", "fr")]
            equivalent_to = [Patient & presentsSymptom.some(RunnyNose) & presentsSymptom.some(Sneezing)]

        class SuspectedAsthmaPatient(Patient):
            label = [locstr("Suspected Asthma Exacerbation Patient", "en"), locstr("Patient suspect de crise d'asthme", "fr")]
            equivalent_to = [Patient & presentsSymptom.some(Wheezing) & presentsSymptom.some(Dyspnea)]

        # ------------------------------------------------------------------
        # Canonical Anatomical Individuals (to demonstrate transitive partOf)
        # ------------------------------------------------------------------
        inst_resp_sys = RespiratorySystem("inst_RespiratorySystem", label=[locstr("Système respiratoire", "fr")])
        inst_upper_tract = UpperRespiratoryTract("inst_UpperRespiratoryTract", partOf=[inst_resp_sys], label=[locstr("Voies respiratoires supérieures", "fr")])
        inst_lower_tract = LowerRespiratoryTract("inst_LowerRespiratoryTract", partOf=[inst_resp_sys], label=[locstr("Voies respiratoires inférieures", "fr")])
        inst_nasal_cav = NasalCavity("inst_NasalCavity", partOf=[inst_upper_tract], label=[locstr("Cavité nasale", "fr")])
        inst_nasal_muc = NasalMucosa("inst_NasalMucosa", partOf=[inst_nasal_cav], label=[locstr("Muqueuse nasale", "fr")])
        inst_nasopharynx = Nasopharynx("inst_Nasopharynx", partOf=[inst_upper_tract], label=[locstr("Nasopharynx", "fr")])
        inst_pharynx = Pharynx("inst_Pharynx", partOf=[inst_upper_tract], label=[locstr("Pharynx", "fr")])
        inst_sinuses = ParanasalSinuses("inst_ParanasalSinuses", partOf=[inst_upper_tract], label=[locstr("Sinus paranasaux", "fr")])
        inst_lungs = Lungs("inst_Lungs", partOf=[inst_lower_tract], label=[locstr("Poumons", "fr")])
        inst_bronchi = Bronchi("inst_Bronchi", partOf=[inst_lungs], label=[locstr("Bronches", "fr")])
        inst_bronchioles = Bronchioles("inst_Bronchioles", partOf=[inst_bronchi], label=[locstr("Bronchioles", "fr")])
        inst_alveoli = Alveoli("inst_Alveoli", partOf=[inst_lungs], label=[locstr("Alvéoles pulmonaires", "fr")])

        # ------------------------------------------------------------------
        # Canonical Symptom, RiskFactor, Pathogen & Medication Individuals
        # ------------------------------------------------------------------
        s_runny_nose = RunnyNose("sym_RunnyNose")
        s_nasal_cong = NasalCongestion("sym_NasalCongestion")
        s_sneezing = Sneezing("sym_Sneezing")
        s_sore_throat = SoreThroat("sym_SoreThroat")
        s_facial_pain = FacialPain("sym_FacialPain")
        s_anosmia = Anosmia("sym_Anosmia")
        s_dry_cough = DryCough("sym_DryCough")
        s_prod_cough = ProductiveCough("sym_ProductiveCough")
        s_dyspnea = Dyspnea("sym_Dyspnea")
        s_wheezing = Wheezing("sym_Wheezing")
        s_chest_pain = ChestPain("sym_ChestPain")
        s_mild_fever = MildFever("sym_MildFever")
        s_high_fever = HighFever("sym_HighFever")
        s_fatigue = Fatigue("sym_Fatigue")
        s_headache = Headache("sym_Headache")
        s_myalgia = Myalgia("sym_Myalgia")
        s_chills = Chills("sym_Chills")

        rf_childhood = Childhood("rf_Childhood")
        rf_elderly = ElderlyAge("rf_ElderlyAge")
        rf_contact = CloseContactWithInfectedPerson("rf_CloseContact")
        rf_crowded = CrowdedEnvironments("rf_CrowdedEnvironments")
        rf_immuno = WeakenedImmuneSystem("rf_WeakenedImmuneSystem")
        rf_smoking = Smoking("rf_Smoking")
        rf_pollution = AirPollution("rf_AirPollution")
        rf_allergen = AllergenExposure("rf_AllergenExposure")
        rf_penicillin_allergy = PenicillinAllergy("rf_PenicillinAllergy")
        rf_ulcer = PepticUlcerHistory("rf_PepticUlcerHistory")

        # Canonical Disease & Medication Individuals (for patient diagnosedWith / prescribedMedication assertions)
        dis_nasopharyngitis = AcuteNasopharyngitis("dis_AcuteNasopharyngitis")
        dis_sinusitis = AcuteSinusitis("dis_AcuteSinusitis")
        dis_pharyngitis = AcutePharyngitis("dis_AcutePharyngitis")
        dis_bronchitis = AcuteBronchitis("dis_AcuteBronchitis")
        dis_pneumonia = CommunityAcquiredPneumonia("dis_CommunityAcquiredPneumonia")
        dis_influenza = ViralInfluenza("dis_ViralInfluenza")
        dis_covid = COVID19("dis_COVID19")
        dis_asthma = BronchialAsthma("dis_BronchialAsthma")
        dis_copd = COPD("dis_COPD")
        dis_rhinitis = AllergicRhinitis("dis_AllergicRhinitis")

        med_amoxicillin = Amoxicillin("med_Amoxicillin")
        med_azithromycin = Azithromycin("med_Azithromycin")
        med_salbutamol = Salbutamol("med_Salbutamol")
        med_ipratropium = Ipratropium("med_Ipratropium")
        med_budesonide = Budesonide("med_Budesonide")
        med_prednisolone = Prednisolone("med_Prednisolone")
        med_paracetamol = Paracetamol("med_Paracetamol")
        med_ibuprofen = Ibuprofen("med_Ibuprofen")
        med_oseltamivir = Oseltamivir("med_Oseltamivir")
        med_cetirizine = Cetirizine("med_Cetirizine")
        med_acetylcysteine = Acetylcysteine("med_Acetylcysteine")

        # ------------------------------------------------------------------
        # Sample Hospital Patients (ABox for Demonstration & SPARQL)
        # ------------------------------------------------------------------
        p1 = Patient(
            "Patient_01_Karim",
            patientName=["Karim Benali"],
            patientAge=[68],
            bodyTemperature=[39.4],
            oxygenSaturation=[91],
            severityLevel=["URGENT"],
            presentsSymptom=[s_high_fever, s_prod_cough, s_dyspnea, s_chest_pain, s_chills],
            hasRiskProfile=[rf_elderly, rf_smoking],
            diagnosedWith=[dis_pneumonia],
            prescribedMedication=[med_amoxicillin, med_azithromycin, med_paracetamol],
        )
        p2 = Patient(
            "Patient_02_Lina",
            patientName=["Lina Mansouri"],
            patientAge=[9],
            bodyTemperature=[37.9],
            oxygenSaturation=[99],
            severityLevel=["MODÉRÉ"],
            presentsSymptom=[s_runny_nose, s_nasal_cong, s_sneezing, s_sore_throat, s_mild_fever],
            hasRiskProfile=[rf_childhood, rf_crowded],
            diagnosedWith=[dis_nasopharyngitis],
            prescribedMedication=[med_paracetamol, med_cetirizine],
        )
        p3 = Patient(
            "Patient_03_Yanis",
            patientName=["Yanis Haddad"],
            patientAge=[14],
            bodyTemperature=[36.9],
            oxygenSaturation=[94],
            severityLevel=["URGENT"],
            presentsSymptom=[s_wheezing, s_dyspnea, s_dry_cough],
            hasRiskProfile=[rf_allergen, rf_childhood],
            diagnosedWith=[dis_asthma],
            prescribedMedication=[med_salbutamol, med_budesonide],
        )
        p4 = Patient(
            "Patient_04_Salma",
            patientName=["Salma Khelifi"],
            patientAge=[34],
            bodyTemperature=[39.1],
            oxygenSaturation=[97],
            severityLevel=["URGENT"],
            presentsSymptom=[s_high_fever, s_dry_cough, s_anosmia, s_fatigue, s_myalgia],
            hasRiskProfile=[rf_contact],
            diagnosedWith=[dis_covid],
            prescribedMedication=[med_paracetamol, med_prednisolone],
        )
        p5 = Patient(
            "Patient_05_Omar",
            patientName=["Omar Ziani"],
            patientAge=[71],
            bodyTemperature=[37.1],
            oxygenSaturation=[90],
            severityLevel=["URGENT"],
            presentsSymptom=[s_dyspnea, s_prod_cough, s_wheezing, s_fatigue],
            hasRiskProfile=[rf_smoking, rf_elderly, rf_pollution],
            diagnosedWith=[dis_copd],
            prescribedMedication=[med_ipratropium, med_salbutamol, med_budesonide, med_acetylcysteine],
        )
        p6 = Patient(
            "Patient_06_Nadia",
            patientName=["Nadia Toumi"],
            patientAge=[27],
            bodyTemperature=[38.8],
            oxygenSaturation=[98],
            severityLevel=["URGENT"],
            presentsSymptom=[s_sore_throat, s_high_fever, s_headache, s_fatigue],
            hasRiskProfile=[rf_contact, rf_penicillin_allergy],
            diagnosedWith=[dis_pharyngitis],
            prescribedMedication=[med_azithromycin, med_paracetamol],
        )

    # Add property chain axiom: affects o partOf -> affects (SNOMED CT-style anatomical propagation)
    with onto:
        affects.property_chain.append(PropertyChain([affects, partOf]))
        onto.metadata.label.append(locstr("Hospital Respiratory Diseases Ontology (SNOMED CT-Inspired)", "en"))
        onto.metadata.label.append(locstr("Ontologie Médicale Hospitalière des Maladies Respiratoires (inspirée de SNOMED CT)", "fr"))
        onto.metadata.comment.append(locstr(
            "Ontologie OWL 2 DL dédiée au raisonnement diagnostique hospitalier sur les pathologies respiratoires, "
            "inspirée de la structure hiérarchique et méréologique de SNOMED CT.",
            "fr",
        ))

    # Save directly via Owlready2 in clean standard RDF/XML (Protégé + RDFLib + OWL API compatible)
    onto.save(file=str(OUTPUT_OWL), format="rdfxml")
    return OUTPUT_OWL


if __name__ == "__main__":
    out_path = build_ontology()
    g = Graph()
    g.parse(str(out_path), format="xml")
    print(f"Successfully built {out_path} with {len(g)} RDF triples.")
