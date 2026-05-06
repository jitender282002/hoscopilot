"""Enhanced username search with fuzzy matching and intelligent suggestions."""

import re
import unicodedata
from dataclasses import dataclass
from typing import List, Dict


@dataclass
class UsernameSearchResult:
    """Result of username search with relevance scoring."""

    username: str
    relevance_score: float  # 0.0 to 1.0
    match_type: str  # 'exact', 'fuzzy', 'partial', 'soundex'
    highlighted: str  # Username with matched parts highlighted
    distance: int  # Levenshtein distance from query


class UsernameSearchService:
    """Service for intelligent username searching and matching."""

    def __init__(self):
        self._soundex_cache = {}
        self._levenshtein_cache = {}

    def search_usernames(
        self,
        query: str,
        username_list: List[str],
        max_results: int = 10,
        min_relevance: float = 0.3,
    ) -> List[UsernameSearchResult]:
        """
        Search for usernames with intelligent matching.

        Args:
            query: Search query
            username_list: List of usernames to search in
            max_results: Maximum number of results to return
            min_relevance: Minimum relevance score threshold

        Returns:
            List of search results sorted by relevance
        """
        if not query or not username_list:
            return []

        # Normalize query
        normalized_query = self._normalize_search_query(query)

        results = []
        for username in username_list:
            result = self._calculate_match_score(normalized_query, username)
            if result.relevance_score >= min_relevance:
                results.append(result)

        # Sort by relevance score (descending)
        results.sort(key=lambda x: x.relevance_score, reverse=True)

        return results[:max_results]

    def _normalize_search_query(self, query: str) -> str:
        """Normalize search query for consistent matching."""
        # Remove diacritics
        normalized = unicodedata.normalize("NFKD", query)
        normalized = "".join(c for c in normalized if not unicodedata.combining(c))

        # Convert to lowercase and normalize spaces
        normalized = re.sub(r"\s+", "_", normalized.lower().strip())

        # Remove special characters except underscores
        normalized = re.sub(r"[^a-z0-9_]", "", normalized)

        return normalized

    def _calculate_match_score(self, query: str, username: str) -> UsernameSearchResult:
        """Calculate match score between query and username."""
        normalized_username = username.lower()

        # Exact match
        if query == normalized_username:
            return UsernameSearchResult(
                username=username,
                relevance_score=1.0,
                match_type="exact",
                highlighted=f"**{username}**",
                distance=0,
            )

        # Check different match types
        scores = []

        # 1. Contains match (query is substring)
        if query in normalized_username:
            score = len(query) / len(normalized_username)
            highlighted = self._highlight_match(username, query)
            scores.append(
                (score, "contains", highlighted, len(normalized_username) - len(query))
            )

        # 2. Partial match (username contains query parts)
        if any(part in normalized_username for part in query.split("_")):
            score = 0.7 * (len(query) / len(normalized_username))
            highlighted = self._highlight_partial_match(username, query)
            scores.append(
                (
                    score,
                    "partial",
                    highlighted,
                    self._levenshtein_distance(query, normalized_username),
                )
            )

        # 3. Fuzzy match (Levenshtein distance)
        distance = self._levenshtein_distance(query, normalized_username)
        max_len = max(len(query), len(normalized_username))
        if max_len > 0:
            fuzzy_score = 1.0 - (distance / max_len)
            if fuzzy_score > 0.5:  # Only consider decent fuzzy matches
                highlighted = self._highlight_fuzzy_match(username, query)
                scores.append((fuzzy_score, "fuzzy", highlighted, distance))

        # 4. Soundex match (phonetic similarity)
        if self._soundex_match(query, normalized_username):
            score = 0.6  # Moderate confidence for soundex
            highlighted = f"~{username}~"  # Use tilde for soundex matches
            scores.append((score, "soundex", highlighted, distance))

        # Return the best match
        if scores:
            best_score, best_type, best_highlighted, best_distance = max(
                scores, key=lambda x: x[0]
            )
            return UsernameSearchResult(
                username=username,
                relevance_score=best_score,
                match_type=best_type,
                highlighted=best_highlighted,
                distance=best_distance,
            )

        # No significant match found
        return UsernameSearchResult(
            username=username,
            relevance_score=0.0,
            match_type="none",
            highlighted=username,
            distance=len(normalized_username),
        )

    def _highlight_match(self, username: str, query: str) -> str:
        """Highlight exact matches in username."""
        pattern = re.compile(re.escape(query), re.IGNORECASE)
        return pattern.sub(lambda m: f"**{m.group()}**", username)

    def _highlight_partial_match(self, username: str, query: str) -> str:
        """Highlight partial matches in username."""
        parts = query.split("_")
        highlighted = username.lower()

        for part in parts:
            if part in highlighted:
                pattern = re.compile(re.escape(part), re.IGNORECASE)
                highlighted = pattern.sub(lambda m: f"*{m.group()}*", highlighted)

        return highlighted

    def _highlight_fuzzy_match(self, username: str, query: str) -> str:
        """Highlight fuzzy matches in username."""
        # Simple approach: highlight common characters
        highlighted = ""
        query_lower = query.lower()
        username_lower = username.lower()

        i = j = 0
        while i < len(username_lower) and j < len(query_lower):
            if username_lower[i] == query_lower[j]:
                highlighted += f"**{username[i]}**"
                j += 1
            else:
                highlighted += username[i]
            i += 1

        # Add remaining characters
        if i < len(username):
            highlighted += username[i:]

        return highlighted

    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculate Levenshtein distance between two strings."""
        cache_key = (s1, s2)
        if cache_key in self._levenshtein_cache:
            return self._levenshtein_cache[cache_key]

        if len(s1) < len(s2):
            s1, s2 = s2, s1

        if len(s2) == 0:
            return len(s1)

        previous_row = list(range(len(s2) + 1))
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        distance = previous_row[-1]
        self._levenshtein_cache[cache_key] = distance
        return distance

    def _soundex_match(self, s1: str, s2: str) -> bool:
        """Check if two strings match phonetically using Soundex."""
        return self._soundex(s1) == self._soundex(s2)

    def _soundex(self, s: str) -> str:
        """Generate Soundex code for a string."""
        if s in self._soundex_cache:
            return self._soundex_cache[s]

        # Simple Soundex implementation
        s = s.upper()

        # Keep first letter
        first_letter = s[0] if s else ""

        # Replace consonants with digits
        consonants = {
            "B": "1",
            "F": "1",
            "P": "1",
            "V": "1",
            "C": "2",
            "G": "2",
            "J": "2",
            "K": "2",
            "Q": "2",
            "S": "2",
            "X": "2",
            "Z": "2",
            "D": "3",
            "T": "3",
            "L": "4",
            "M": "5",
            "N": "5",
            "R": "6",
        }

        # Remove vowels, H, W, Y
        vowels = {"A", "E", "I", "O", "U", "H", "W", "Y"}

        # Convert consonants to digits
        result = [first_letter]
        for char in s[1:]:
            if char in consonants:
                digit = consonants[char]
                # Avoid duplicate digits
                if result[-1] != digit:
                    result.append(digit)
            elif char not in vowels:
                result.append(char)

        # Pad with zeros or truncate to 4 characters
        soundex_code = "".join(result[:4]).ljust(4, "0")

        self._soundex_cache[s] = soundex_code
        return soundex_code

    def find_similar_usernames(
        self, username: str, username_list: List[str], max_results: int = 5
    ) -> List[UsernameSearchResult]:
        """
        Find usernames similar to the given username.

        Args:
            username: Username to find similarities for
            username_list: List of usernames to search in
            max_results: Maximum number of similar usernames to return

        Returns:
            List of similar usernames
        """
        return self.search_usernames(
            query=username,
            username_list=username_list,
            max_results=max_results,
            min_relevance=0.4,  # Higher threshold for similarity
        )

    def suggest_corrections(
        self, typo_username: str, username_list: List[str], max_suggestions: int = 3
    ) -> List[str]:
        """
        Suggest corrections for a potentially misspelled username.

        Args:
            typo_username: Username that might contain typos
            username_list: List of valid usernames
            max_suggestions: Maximum number of suggestions

        Returns:
            List of suggested corrections
        """
        results = self.search_usernames(
            query=typo_username,
            username_list=username_list,
            max_results=max_suggestions * 2,  # Get more to filter better
            min_relevance=0.3,
        )

        # Filter for likely corrections (exclude exact matches)
        corrections = [
            result.username
            for result in results
            if result.match_type != "exact" and result.relevance_score > 0.5
        ]

        return corrections[:max_suggestions]

    def batch_search(
        self,
        queries: List[str],
        username_list: List[str],
        max_results_per_query: int = 5,
    ) -> Dict[str, List[UsernameSearchResult]]:
        """
        Perform batch search for multiple queries.

        Args:
            queries: List of search queries
            username_list: List of usernames to search in
            max_results_per_query: Maximum results per query

        Returns:
            Dictionary mapping queries to their search results
        """
        results = {}
        for query in queries:
            results[query] = self.search_usernames(
                query=query,
                username_list=username_list,
                max_results=max_results_per_query,
            )

        return results
