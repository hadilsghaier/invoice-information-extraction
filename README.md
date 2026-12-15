# Invoice Information Extraction – Extraction d'informations depuis les factures

## Présentation du projet

Ce projet consiste à développer un système d'extraction automatique d'informations à partir de factures.

L'objectif est d'identifier et d'extraire les principales informations contenues dans les factures, notamment le nom du fournisseur, le numéro de facture, la date, le montant hors taxes (HT), la taxe et le montant toutes taxes comprises (TTC).

Le projet s'inscrit dans le domaine du **Traitement Automatique du Langage Naturel (TALN)** et de l'automatisation du traitement documentaire.

## Objectifs

- Automatiser l'extraction des informations depuis les factures.
- Identifier les champs importants dans les documents.
- Extraire les données structurées au format JSON.
- Évaluer la précision de l'extraction.
- Comparer les informations extraites avec les données de référence.

## Dataset

Le projet utilise le dataset **Invoice Extraction Benchmark**.

- Nombre de factures : **181**
- Nombre de doublons détectés : **0**

Les informations recherchées sont :

- `vendor` : nom du fournisseur.
- `invoice_number` : numéro de facture.
- `date` : date de facturation.
- `subtotal` : montant hors taxes (HT).
- `tax` : montant de la taxe.
- `total` : montant toutes taxes comprises (TTC).

## Technologies et méthodes utilisées

- **Python** : développement et traitement des données.
- **JSON** : représentation structurée des informations extraites.
- **Regex (Expressions régulières)** : identification et extraction de certains champs.
- **TALN** : traitement et compréhension des informations textuelles des factures.
- **Google Colab** : environnement de développement.

## Méthodologie

1. Chargement et exploration du dataset.
2. Vérification des factures et détection des doublons.
3. Analyse du contenu des factures.
4. Extraction des informations recherchées.
5. Structuration des résultats au format JSON.
6. Validation et comparaison avec les données de référence.
7. Calcul des métriques d'évaluation.

## Résultats

Les performances obtenues sur les 181 factures sont les suivantes :

| Champ | Accuracy |
|---|---:|
| Fournisseur (Vendor) | 98,34 % |
| Numéro de facture | 92,09 % |
| Date | 100 % |
| Sous-total (HT) | 100 % |
| Taxe (Tax) | 100 % |
| Total (TTC) | 100 % |

Les résultats montrent une bonne précision globale dans l'extraction des informations, avec une amélioration de l'extraction du champ `tax` après la correction des expressions régulières.

## Structure du projet

```text
invoice-information-extraction/
│
├── README.md
├── notebooks/
│   └── invoice_extraction.ipynb
├── dataset/
├── presentation/
│   ├── presentation.pptx


## Conclusion

Ce projet démontre l'intérêt de l'automatisation de l'extraction d'informations depuis les factures. Il permet de transformer des données documentaires en informations structurées exploitables par des systèmes informatiques.

## Auteur

Projet académique réalisé dans le cadre de la formation en Data Science.

**Domaine :** Traitement Automatique du Langage Naturel (TALN)  
**Thématique :** Extraction automatique d'informations
