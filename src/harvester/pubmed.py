"""
pubmed.py — PubMed E-utilities harvester

Searches PubMed for scientific articles mentioning specific drugs
and extracts abstracts with clinical results.

API docs: https://www.ncbi.nlm.nih.gov/books/NBK25500/
Rate limit: 3 req/s without API key, 10 req/s with key.
"""

import logging
import os
import time
import xml.etree.ElementTree as ET

import requests
from typing import Optional

logger = logging.getLogger(__name__)


class PubMedHarvester:
    """Scientific article harvester from PubMed."""

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def __init__(self, api_key: Optional[str] = None, max_results: int = 20):
        self.api_key = api_key or os.getenv("PUBMED_API_KEY", "")
        self.max_results = max_results
        self.session = requests.Session()
        self.delay = 0.15 if self.api_key else 0.4

    # ──────────────────────────────────────────────
    # Public methods
    # ──────────────────────────────────────────────

    def search_by_query(self, query: str) -> list[dict]:
        """Search articles using a pre-built PubMed query."""
        return self._search(query)

    def search_by_drug(self, drug_name: str) -> list[dict]:
        """Search articles about a drug, prioritizing clinical trials and reviews."""
        query = f'"{drug_name}"[Title/Abstract] AND (clinical trial[pt] OR review[pt])'
        return self._search(query)

    def search_by_drug_comparison(self, drug1: str, drug2: str) -> list[dict]:
        """Search articles mentioning two drugs together (comparisons)."""
        query = f'("{drug1}"[Title/Abstract] AND "{drug2}"[Title/Abstract])'
        return self._search(query)

    def search_by_condition_and_drug(self, condition: str, drug: str) -> list[dict]:
        """Search articles about a drug in a specific condition."""
        query = f'"{drug}"[Title/Abstract] AND "{condition}"[Title/Abstract]'
        return self._search(query)

    # ──────────────────────────────────────────────
    # Internal logic
    # ──────────────────────────────────────────────

    def _search(self, query: str) -> list[dict]:
        """
        Full PubMed search flow:
        1. esearch — get list of PMIDs
        2. efetch — get details for each article
        """
        pmids = self._esearch(query)
        if not pmids:
            return []

        articles = []
        for i in range(0, len(pmids), 20):
            batch = pmids[i : i + 20]
            results = self._efetch(batch)
            articles.extend(results)
            time.sleep(self.delay)

        return articles

    def _esearch(self, query: str) -> list[str]:
        """Search PubMed and return list of PMIDs."""
        params = {
            "db": "pubmed",
            "term": query,
            "retmax": self.max_results,
            "retmode": "json",
            "sort": "relevance",
        }
        if self.api_key:
            params["api_key"] = self.api_key

        try:
            response = self.session.get(
                f"{self.BASE_URL}/esearch.fcgi", params=params, timeout=30
            )
            response.raise_for_status()
            data = response.json()
            time.sleep(self.delay)

            result = data.get("esearchresult", {})
            total = int(result.get("count", 0))
            pmids = result.get("idlist", [])

            logger.info("[PubMed] Found %d articles, fetching %d", total, len(pmids))
            return pmids

        except requests.RequestException as e:
            logger.warning("[PubMed] esearch error: %s", e)
            return []

    def _efetch(self, pmids: list[str]) -> list[dict]:
        """Fetch full details for a list of PMIDs."""
        params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml",
            "rettype": "abstract",
        }
        if self.api_key:
            params["api_key"] = self.api_key

        try:
            response = self.session.get(
                f"{self.BASE_URL}/efetch.fcgi", params=params, timeout=30
            )
            response.raise_for_status()
            return self._parse_xml(response.text)

        except requests.RequestException as e:
            logger.warning("[PubMed] efetch error: %s", e)
            return []

    def _parse_xml(self, xml_text: str) -> list[dict]:
        """Parse PubMed XML and extract useful fields."""
        articles = []
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as e:
            logger.warning("[PubMed] XML parse error: %s", e)
            return []

        for article_xml in root.findall(".//PubmedArticle"):
            medline = article_xml.find("MedlineCitation")
            if medline is None:
                continue

            article = medline.find("Article")
            if article is None:
                continue

            # PMID
            pmid_elem = medline.find("PMID")
            pmid = (pmid_elem.text or "") if pmid_elem is not None else ""

            # Title
            title_elem = article.find("ArticleTitle")
            title = (title_elem.text or "") if title_elem is not None else ""

            # Abstract (can have multiple sections)
            abstract_text = ""
            abstract_elem = article.find("Abstract")
            if abstract_elem is not None:
                parts = []
                for text_elem in abstract_elem.findall("AbstractText"):
                    label = text_elem.get("Label", "")
                    content = text_elem.text or ""
                    if label:
                        parts.append(f"{label}: {content}")
                    else:
                        parts.append(content)
                abstract_text = " ".join(parts)

            # Authors
            authors = []
            author_list = article.find("AuthorList")
            if author_list is not None:
                for author in author_list.findall("Author"):
                    last_name = author.findtext("LastName", "")
                    first_name = author.findtext("ForeName", "")
                    if last_name:
                        authors.append(f"{last_name} {first_name}".strip())

            # Journal and date
            journal = article.find("Journal")
            journal_name = ""
            year = ""
            if journal is not None:
                journal_name = journal.findtext("Title", "")
                pub_date = journal.find(".//PubDate")
                if pub_date is not None:
                    year = pub_date.findtext("Year", "")

            # MeSH terms
            mesh_terms = []
            mesh_list = medline.find("MeshHeadingList")
            if mesh_list is not None:
                for heading in mesh_list.findall("MeshHeading"):
                    descriptor = heading.find("DescriptorName")
                    if descriptor is not None and descriptor.text:
                        mesh_terms.append(descriptor.text)

            articles.append({
                "pmid": pmid,
                "title": title,
                "abstract": abstract_text,
                "authors": authors[:5],
                "journal": journal_name,
                "year": year,
                "mesh_terms": mesh_terms,
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                "source": "PubMed",
            })

        return articles
