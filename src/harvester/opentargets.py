"""
opentargets.py — OpenTargets Platform API (GraphQL) harvester

Connects to the OpenTargets GraphQL API to retrieve:
- Molecular targets for a drug
- Mechanism of action
- Approved indications
- Drugs sharing a target

API: https://api.platform.opentargets.org/api/v4/graphql
Docs: https://platform-docs.opentargets.org/
"""

import logging
import time
import requests
from typing import Optional

logger = logging.getLogger(__name__)


class OpenTargetsHarvester:
    """Drug and target data harvester from OpenTargets."""

    API_URL = "https://api.platform.opentargets.org/api/v4/graphql"

    def __init__(self, request_delay: float = 0.3):
        self.delay = request_delay
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    # ──────────────────────────────────────────────
    # Public methods
    # ──────────────────────────────────────────────

    def search_drug(self, drug_name: str) -> list[dict]:
        """Search a drug by name and return detailed info: targets, MoA, indications."""
        search_results = self._search_entity(drug_name, entity_type="drug")
        if not search_results:
            return []

        detailed_drugs = []
        for drug in search_results[:5]:
            drug_id = drug.get("id", "")
            if drug_id:
                details = self._get_drug_details(drug_id)
                if details:
                    detailed_drugs.append(details)
                time.sleep(self.delay)

        return detailed_drugs

    def search_drugs_by_target(self, target_id: str) -> list[dict]:
        """Given a target ID, find all drugs that act on it."""
        query = """
        query DrugsByTarget($targetId: String!) {
            target(ensemblId: $targetId) {
                id
                approvedSymbol
                approvedName
                drugAndClinicalCandidates {
                    count
                    rows {
                        drug {
                            id
                            name
                            drugType
                            maximumClinicalStage
                            mechanismsOfAction {
                                rows {
                                    mechanismOfAction
                                    actionType
                                }
                            }
                        }
                        diseases {
                            disease {
                                id
                                name
                            }
                        }
                        maxClinicalStage
                    }
                }
            }
        }
        """
        data = self._execute_query(query, {"targetId": target_id})
        if not data or not data.get("target"):
            return []

        target_info = data["target"]
        rows = (target_info.get("drugAndClinicalCandidates") or {}).get("rows", [])

        drugs_dict = {}
        for row in rows:
            drug = row.get("drug", {})
            drug_id = drug.get("id", "")
            if not drug_id or drug_id in drugs_dict:
                continue

            moa_rows = (drug.get("mechanismsOfAction") or {}).get("rows", [])

            indications = []
            for d_item in row.get("diseases", []):
                disease = d_item.get("disease") or {}
                if disease and disease.get("name"):
                    indications.append({
                        "disease": disease.get("name", ""),
                        "disease_id": disease.get("id", ""),
                    })

            drugs_dict[drug_id] = {
                "id": drug_id,
                "name": drug.get("name", ""),
                "type": drug.get("drugType", ""),
                "max_phase": row.get("maxClinicalStage", ""),
                "mechanism_of_action": [m.get("mechanismOfAction", "") for m in moa_rows],
                "action_type": [m.get("actionType", "") for m in moa_rows],
                "target_id": target_info.get("id", ""),
                "target_symbol": target_info.get("approvedSymbol", ""),
                "target_name": target_info.get("approvedName", ""),
                "indications": indications,
                "source": "OpenTargets",
            }

        return list(drugs_dict.values())

    def search_drugs_by_disease(self, disease_name: str) -> list[dict]:
        """Search drugs associated with a disease."""
        results = self._search_entity(disease_name, entity_type="disease")
        if not results:
            return []

        disease_id = results[0].get("id", "")
        if not disease_id:
            return []

        return self._get_drugs_by_disease(disease_id)

    def get_drug_details(self, chembl_id: str) -> Optional[dict]:
        """Public wrapper: fetch full drug details (targets, MoA, indications)
        by ChEMBL id. Used by app.py to enrich seed drugs that came from
        less-detailed searches (e.g., disease or target-based)."""
        return self._get_drug_details(chembl_id)

    def search_target(self, term: str) -> Optional[dict]:
        """Search for a target/gene by name or symbol.
        Returns the first hit as a dict {id, name, entity, description},
        or None if nothing was found.

        Used by app.py to resolve mechanism queries like 'BRAF inhibitor'
        → BRAF target → drugs acting on BRAF.
        """
        hits = self._search_entity(term, entity_type="target")
        if not hits:
            return None
        return hits[0]

    # ──────────────────────────────────────────────
    # Internal GraphQL queries
    # ──────────────────────────────────────────────

    def _search_entity(self, term: str, entity_type: str = "drug") -> list[dict]:
        """General entity search (drugs, targets, diseases)."""
        query = """
        query Search($term: String!, $entityNames: [String!]) {
            search(queryString: $term, entityNames: $entityNames, page: {size: 10, index: 0}) {
                hits {
                    id
                    name
                    entity
                    description
                }
            }
        }
        """
        entity_map = {"drug": ["drug"], "target": ["target"], "disease": ["disease"]}
        entities = entity_map.get(entity_type, ["drug"])

        data = self._execute_query(query, {"term": term, "entityNames": entities})
        if not data or not data.get("search"):
            return []

        return data["search"].get("hits", [])

    def _get_drug_details(self, drug_id: str) -> Optional[dict]:
        """Get full details for a drug by its chemblId."""
        query = """
        query DrugDetails($chemblId: String!) {
            drug(chemblId: $chemblId) {
                id
                name
                drugType
                maximumClinicalStage
                description
                mechanismsOfAction {
                    rows {
                        mechanismOfAction
                        actionType
                        targets {
                            id
                            approvedSymbol
                            approvedName
                        }
                    }
                }
                indications {
                    rows {
                        disease {
                            id
                            name
                        }
                    }
                }
            }
        }
        """
        data = self._execute_query(query, {"chemblId": drug_id})
        if not data or not data.get("drug"):
            return None

        drug = data["drug"]
        moa_rows = (drug.get("mechanismsOfAction") or {}).get("rows", [])
        indication_rows = (drug.get("indications") or {}).get("rows", [])

        targets = []
        for moa in moa_rows:
            for t in (moa.get("targets") or []):
                targets.append({
                    "id": t.get("id", ""),
                    "symbol": t.get("approvedSymbol", ""),
                    "name": t.get("approvedName", ""),
                })

        return {
            "id": drug.get("id", ""),
            "name": drug.get("name", ""),
            "type": drug.get("drugType", ""),
            "max_phase": drug.get("maximumClinicalStage", ""),
            "description": drug.get("description", ""),
            "mechanism_of_action": [m.get("mechanismOfAction", "") for m in moa_rows],
            "action_type": [m.get("actionType", "") for m in moa_rows],
            "targets": targets,
            "indications": [
                {
                    "disease": (r.get("disease") or {}).get("name", ""),
                    "disease_id": (r.get("disease") or {}).get("id", ""),
                }
                for r in indication_rows
            ],
            "source": "OpenTargets",
        }

    def _get_drugs_by_disease(self, disease_id: str) -> list[dict]:
        """Get drugs associated with a disease by its EFO ID."""
        query = """
        query DrugsByDisease($efoId: String!) {
            disease(efoId: $efoId) {
                id
                name
                drugAndClinicalCandidates {
                    count
                    rows {
                        drug {
                            id
                            name
                            drugType
                            maximumClinicalStage
                            mechanismsOfAction {
                                rows {
                                    mechanismOfAction
                                    actionType
                                }
                            }
                        }
                        maxClinicalStage
                    }
                }
            }
        }
        """
        data = self._execute_query(query, {"efoId": disease_id})
        if not data or not data.get("disease"):
            return []

        disease_info = data["disease"]
        rows = (disease_info.get("drugAndClinicalCandidates") or {}).get("rows", [])

        drugs_dict = {}
        for row in rows:
            drug = row.get("drug") or {}
            drug_id = drug.get("id", "")
            if drug_id and drug_id not in drugs_dict:
                moa_rows = (drug.get("mechanismsOfAction") or {}).get("rows", [])
                drugs_dict[drug_id] = {
                    "id": drug_id,
                    "name": drug.get("name", ""),
                    "type": drug.get("drugType", ""),
                    "max_phase": drug.get("maximumClinicalStage", ""),
                    "mechanism_of_action": [m.get("mechanismOfAction", "") for m in moa_rows],
                    "action_type": [m.get("actionType", "") for m in moa_rows],
                    "phase_in_indication": row.get("maxClinicalStage", ""),
                    "disease": disease_info.get("name", ""),
                    "source": "OpenTargets",
                }

        return list(drugs_dict.values())

    # ──────────────────────────────────────────────
    # Utilities
    # ──────────────────────────────────────────────

    def _execute_query(self, query: str, variables: dict) -> Optional[dict]:
        """Execute a GraphQL query against OpenTargets."""
        payload = {"query": query, "variables": variables}
        try:
            response = self.session.post(self.API_URL, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            if "errors" in result:
                logger.warning("[OpenTargets] Query errors: %s", result['errors'])
                return None
            return result.get("data")
        except requests.RequestException as e:
            logger.warning("[OpenTargets] Connection error: %s", e)
            return None
