"""
clinicaltrials.py — ClinicalTrials.gov API v2 harvester

Connects to the public ClinicalTrials.gov API to search clinical trials
by drug name, medical condition, or intervention.

API docs: https://clinicaltrials.gov/data-api/api
"""

import logging
import time
import requests
from typing import Optional

logger = logging.getLogger(__name__)


class ClinicalTrialsHarvester:
    """Clinical trial data harvester from ClinicalTrials.gov API v2."""

    BASE_URL = "https://clinicaltrials.gov/api/v2/studies"

    REQUESTED_FIELDS = [
        "NCTId",
        "BriefTitle",
        "OfficialTitle",
        "OverallStatus",
        "Phase",
        "Condition",
        "InterventionName",
        "InterventionType",
        "InterventionDescription",
        "LeadSponsorName",
        "StartDate",
        "CompletionDate",
        "EnrollmentCount",
        "BriefSummary",
    ]

    def __init__(self, max_results: int = 100, page_delay: float = 0.5):
        self.max_results = max_results
        self.page_delay = page_delay
        self.session = requests.Session()

    # ──────────────────────────────────────────────
    # Public search methods
    # ──────────────────────────────────────────────

    def search_by_drug(self, drug_name: str) -> list[dict]:
        """Search trials that use a specific drug as intervention."""
        return self._search(query_intervention=drug_name)

    def search_by_condition(self, condition: str) -> list[dict]:
        """Search trials for a specific condition/disease."""
        return self._search(query_condition=condition)

    def search_by_term(self, term: str) -> list[dict]:
        """General search by free-text term."""
        return self._search(query_term=term)

    # ──────────────────────────────────────────────
    # Internal logic
    # ──────────────────────────────────────────────

    def _search(
        self,
        query_term: Optional[str] = None,
        query_condition: Optional[str] = None,
        query_intervention: Optional[str] = None,
        phases: Optional[list[str]] = None,
    ) -> list[dict]:
        """
        Executes paginated search against the API v2.

        Returns:
            List of dicts with parsed study data.
        """
        params = {
            "format": "json",
            "pageSize": min(self.max_results, 100),
            "fields": "|".join(self.REQUESTED_FIELDS),
        }

        if query_term:
            params["query.term"] = query_term
        if query_condition:
            params["query.cond"] = query_condition
        if query_intervention:
            params["query.intr"] = query_intervention
        if phases:
            params["filter.phase"] = ",".join(phases)

        studies = []
        next_token = None

        while len(studies) < self.max_results:
            if next_token:
                params["pageToken"] = next_token

            try:
                response = self.session.get(self.BASE_URL, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
            except requests.RequestException as e:
                logger.warning("[ClinicalTrials] Search error: %s", e)
                break

            for raw_study in data.get("studies", []):
                parsed_study = self._parse_study(raw_study)
                studies.append(parsed_study)

                if len(studies) >= self.max_results:
                    break

            next_token = data.get("nextPageToken")
            if not next_token:
                break

            time.sleep(self.page_delay)

        return studies

    def _parse_study(self, raw_study: dict) -> dict:
        """Extracts useful fields from a study into a flat dict."""
        protocol = raw_study.get("protocolSection", {})
        identification = protocol.get("identificationModule", {})
        status_module = protocol.get("statusModule", {})
        design = protocol.get("designModule", {})
        description = protocol.get("descriptionModule", {})
        sponsor_module = protocol.get("sponsorCollaboratorsModule", {})
        conditions_module = protocol.get("conditionsModule", {})
        interventions_module = protocol.get("armsInterventionsModule", {})

        interventions = interventions_module.get("interventions", [])
        intervention_names = [i.get("name", "") for i in interventions]
        intervention_types = [i.get("type", "") for i in interventions]
        intervention_descriptions = [i.get("description", "") for i in interventions]

        sponsor = sponsor_module.get("leadSponsor", {})
        phases = design.get("phases", [])

        return {
            "nct_id": identification.get("nctId", ""),
            "title": identification.get("briefTitle", ""),
            "official_title": identification.get("officialTitle", ""),
            "status": status_module.get("overallStatus", ""),
            "phase": ", ".join(phases) if phases else "N/A",
            "conditions": conditions_module.get("conditions", []),
            "interventions": intervention_names,
            "intervention_types": intervention_types,
            "intervention_descriptions": intervention_descriptions,
            "sponsor": sponsor.get("name", ""),
            "start_date": status_module.get("startDateStruct", {}).get("date", ""),
            "end_date": status_module.get("completionDateStruct", {}).get("date", ""),
            "enrollment": design.get("enrollmentInfo", {}).get("count", 0),
            "summary": description.get("briefSummary", ""),
            "source": "ClinicalTrials.gov",
        }

    def get_total_results(self, drug_name: str) -> int:
        """Quick query to get total trial count for a drug."""
        params = {
            "format": "json",
            "query.intr": drug_name,
            "pageSize": 1,
            "countTotal": "true",
        }
        try:
            response = self.session.get(self.BASE_URL, params=params, timeout=30)
            response.raise_for_status()
            return response.json().get("totalCount", 0)
        except requests.RequestException as e:
            logger.warning("[ClinicalTrials] Error getting total: %s", e)
            return 0
