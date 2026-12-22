# Mode d'emploi — MediOnto RCR (Ontologie Médicale Hospitalière)

## 1. Présentation générale
Ce projet implémente une **ontologie médicale hospitalière des maladies respiratoires inspirée de SNOMED CT** (`RespiratoryDiseases.owl`), accompagnée d'un moteur de raisonnement diagnostique sémantique en Python, d'une interface web interactive, d'une console SPARQL et d'un notebook Jupyter.

---

## 2. Structure des fichiers remis
- `RespiratoryDiseases.owl` : Fichier ontologique principal au format OWL 2 DL (RDF/XML), ouvrable directement dans **Protégé** et exploitable par RDFLib / Owlready2.
- `app.py` : Point d'entrée principal de l'application (serveur Web ou démonstration CLI).
- `src/` :
  - `ontology_manager.py` : Chargement de l'ontologie, extraction des axiomes TBox/ABox, fermeture transitive `partOf` et chaîne de propriétés `affects o partOf -> affects`.
  - `diagnostic_engine.py` : Moteur de raisonnement diagnostique différentiel, triage clinique (`URGENT`, `MODÉRÉ`, `FAIBLE`) et vérification des contre-indications médicamenteuses.
  - `sparql_queries.py` : Bibliothèque de 11 requêtes SPARQL 1.1 hospitalières.
  - `web_app.py` : Serveur HTTP et API REST (`/api/bootstrap`, `/api/diagnose`, `/api/sparql`, `/api/graph`).
- `static/index.html` : Interface utilisateur Web interactive (fonctionne hors ligne).
- `data/patients_hospital.json` : Cohorte de 10 cas cliniques étiquetés pour l'évaluation.
- `notebook_rcr_ontologie.ipynb` : Notebook Jupyter interactif d'exploration et d'évaluation.
- `scripts/` : Scripts reproductibles (`build_ontology.py`, `evaluate_system.py`, `generate_figures.py`, `build_notebook.py`, `generate_report.py`).
- `Rapport_Projet_RCR.docx` / `Rapport_Projet_RCR.md` : Rapport complet du projet (10–15 pages) incluant captures et analyse critique.

---

## 3. Prérequis et installation
1. Installer **Python 3.10+** (testé avec Python 3.14).
2. Installer les dépendances Python :
   ```bash
   pip install -r requirements.txt
   ```

---

## 4. Utilisation de l'application

### A. Lancer l'application Web interactive (Recommandé)
```bash
python app.py
```
Puis ouvrir un navigateur à l'adresse : **http://127.0.0.1:8080**

L'interface propose 4 onglets :
1. **Diagnostic & Triage Patient** : Charger un patient hospitalier pré-enregistré ou saisir manuellement les symptômes, facteurs de risque, âge, température et SpO2, puis lancer le raisonnement pour obtenir le diagnostic différentiel classé, le niveau de triage OWL, les médicaments recommandés, les alertes de contre-indication et la trace explicable.
2. **Explorateur de Graphe Ontologique** : Visualiser interactivement le graphe sémantique complet ou centré sur une maladie, et cliquer sur chaque nœud pour consulter son code SNOMED CT.
3. **Console SPARQL** : Exécuter les 11 requêtes prédéfinies ou écrire vos propres requêtes SPARQL 1.1.
4. **Métriques & Cohorte Hospitalière** : Consulter les statistiques de l'ontologie, les patients ABox et les inférences méréologiques `partOf+`.

### B. Lancer la démonstration en ligne de commande (CLI)
```bash
python app.py --cli
```

### C. Lancer l'évaluation quantitative sur les 10 cas cliniques
```bash
python scripts/evaluate_system.py
```

### D. Ouvrir l'ontologie dans Protégé
1. Ouvrir **Protégé Desktop** (version 5.5+).
2. Menu **File > Open...** et sélectionner `RespiratoryDiseases.owl`.
3. Dans l'onglet **Reasoner**, choisir **HermiT** (ou **Pellet**), puis cliquer sur **Start reasoner** pour observer la classification automatique des classes définies (`ViralRespiratoryDisease`, `BacterialRespiratoryDisease`, `UrgentTriagePatient`, etc.) et la propagation `affects o partOf`.

### E. Exécuter le Notebook Jupyter
```bash
jupyter notebook notebook_rcr_ontologie.ipynb
```
