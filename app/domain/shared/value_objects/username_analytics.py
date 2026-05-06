"""Username analytics service for enterprise-grade monitoring and insights."""

import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class UsernameAnalytics:
    """Analytics data for username patterns and usage."""

    total_usernames: int
    average_length: float
    length_distribution: Dict[str, int]  # "3-5": 10, "6-10": 25, etc.
    character_usage: Dict[str, int]  # "letters": 100, "numbers": 50, etc.
    pattern_distribution: Dict[str, int]  # "firstname_lastname": 20, etc.
    common_prefixes: List[str]  # ["the_", "real_", "iam_"]
    common_suffixes: List[str]  # ["_123", "_dev", "_2024"]
    reserved_attempts: int  # How many tried reserved words
    change_frequency: float  # Average changes per user
    most_recent: datetime


@dataclass
class UsernamePattern:
    """Pattern analysis for username structures."""

    pattern: str
    count: int
    examples: List[str]
    confidence: float  # How confident we are this is a real pattern


class UsernameAnalyticsService:
    """Service for analyzing username patterns and providing insights."""

    def __init__(self):
        self._pattern_cache = {}
        self._analytics_cache: Optional[UsernameAnalytics] = None
        self._last_updated: Optional[datetime] = None

    def analyze_username(self, username: str) -> Dict[str, any]:
        """
        Analyze a single username for patterns and characteristics.

        Returns:
            Dict with analysis results including patterns, security flags, etc.
        """
        analysis = {
            "username": username,
            "length": len(username),
            "character_types": self._analyze_characters(username),
            "patterns": self._detect_patterns(username),
            "security_flags": self._security_analysis(username),
            "readability_score": self._calculate_readability(username),
            "uniqueness_score": self._calculate_uniqueness(username),
        }

        return analysis

    def _analyze_characters(self, username: str) -> Dict[str, int]:
        """Analyze character composition of username."""
        chars = {
            "letters": len(re.findall(r"[a-z]", username)),
            "numbers": len(re.findall(r"[0-9]", username)),
            "underscores": len(re.findall(r"_", username)),
            "hyphens": len(re.findall(r"-", username)),
            "dots": len(re.findall(r"\.", username)),
        }

        total = sum(chars.values())
        if total > 0:
            chars = {k: v / total for k, v in chars.items()}

        return chars

    def _detect_patterns(self, username: str) -> List[str]:
        """Detect common username patterns."""
        patterns = []

        # Name patterns
        if "_" in username:
            parts = username.split("_")
            if len(parts) == 2 and len(parts[0]) > 2 and len(parts[1]) > 2:
                patterns.append("firstname_lastname")
            if parts[0] in ["the", "real", "iam", "official"]:
                patterns.append("branded_prefix")
            if parts[-1].isdigit():
                patterns.append("suffixed_number")

        # Number patterns
        if re.search(r"\d{4}$", username):
            patterns.append("year_suffix")
        if re.search(r"^\d", username):
            patterns.append("number_prefix")

        # Repeating patterns
        if re.search(r"(.)\1{2,}", username):
            patterns.append("repeating_chars")

        # Word patterns
        common_words = ["user", "admin", "dev", "test", "demo", "sample"]
        if any(word in username for word in common_words):
            patterns.append("contains_common_words")

        return patterns

    def _security_analysis(self, username: str) -> Dict[str, any]:
        """Analyze username for security considerations."""
        flags = {
            "is_random_like": self._is_random_like(username),
            "has_personal_info": self._has_personal_info(username),
            "is_guessable": self._is_guessable(username),
            "risk_score": self._calculate_risk_score(username),
        }

        return flags

    def _is_random_like(self, username: str) -> bool:
        """Check if username appears randomly generated."""
        # Random usernames often have mixed patterns without clear meaning
        has_numbers = bool(re.search(r"\d", username))
        has_letters = bool(re.search(r"[a-z]", username))
        has_mixed_separators = len(set(re.findall(r"[._-]", username))) > 1

        # High entropy-like patterns
        char_variety = len(set(username)) / len(username) if username else 0

        return (
            has_numbers and has_letters and (has_mixed_separators or char_variety > 0.8)
        )

    def _has_personal_info(self, username: str) -> bool:
        """Check if username might contain personal information."""
        # Look for patterns that might be birth years, phone numbers, etc.
        if re.search(r"19[789]\d|20[012]\d", username):  # Birth years
            return True
        if re.search(r"\d{6,}", username):  # Long numbers (phone, ID)
            return True

        # Common name patterns
        if re.search(r"(john|jane|alex|sarah|mike|david)", username):
            return True

        return False

    def _is_guessable(self, username: str) -> bool:
        """Check if username is easily guessable."""
        # Common patterns
        common_patterns = [
            r"^user\d+$",
            r"^test\d+$",
            r"^admin\d+$",
            r"^\w+123$",
            r"^\w+2024$",
        ]

        return any(re.match(pattern, username) for pattern in common_patterns)

    def _calculate_risk_score(self, username: str) -> float:
        """Calculate security risk score (0-100, higher = more risky)."""
        risk = 0.0

        # Length risks
        if len(username) < 6:
            risk += 30
        elif len(username) < 8:
            risk += 15

        # Pattern risks
        if self._is_guessable(username):
            risk += 25
        if self._has_personal_info(username):
            risk += 20
        if re.search(r"(admin|root|system)", username):
            risk += 15

        # Character variety risks
        if not re.search(r"\d", username):
            risk += 10
        if not re.search(r"[._-]", username) and len(username) < 10:
            risk += 5

        return min(risk, 100.0)

    def _calculate_readability(self, username: str) -> float:
        """Calculate readability score (0-100, higher = more readable)."""
        score = 100.0

        # Deductions for confusing patterns
        if re.search(r"(.)\1{2,}", username):  # Repeating chars
            score -= 20
        if re.search(r"[0-9][ol][0-9]", username):  # Confusing numbers
            score -= 10
        if len(set(re.findall(r"[._-]", username))) > 1:  # Mixed separators
            score -= 15

        # Bonus for clear patterns
        if "_" in username and len(username.split("_")) == 2:
            score += 10
        if re.match(r"^[a-z]+$", username):  # Letters only
            score += 5

        return max(score, 0.0)

    def _calculate_uniqueness(self, username: str) -> float:
        """Calculate uniqueness score (0-100, higher = more unique)."""
        # Base uniqueness on character variety and pattern complexity
        char_variety = len(set(username)) / len(username) if username else 0
        pattern_complexity = len(self._detect_patterns(username))

        uniqueness = (char_variety * 50) + (min(pattern_complexity, 5) * 10)
        return min(uniqueness, 100.0)

    def get_username_suggestions(self, base_name: str, count: int = 5) -> List[str]:
        """
        Get intelligent username suggestions based on analysis.

        Returns:
            List of suggested usernames with different strategies.
        """
        base_clean = re.sub(r"[^a-z0-9]", "", base_name.lower())
        suggestions = []

        # Strategy 1: Add meaningful numbers
        suggestions.append(f"{base_clean}{datetime.now().year % 100}")

        # Strategy 2: Add common prefixes
        if len(base_clean) > 3:
            suggestions.extend(
                [
                    f"the_{base_clean}",
                    f"iam_{base_clean}",
                ]
            )

        # Strategy 3: Add professional suffixes
        suggestions.extend(
            [
                f"{base_clean}_dev",
                f"{base_clean}_tech",
                f"{base_clean}_pro",
            ]
        )

        # Strategy 4: Mix with numbers
        suggestions.append(f"{base_clean}_{len(base_clean) * 11}")

        # Strategy 5: Reverse or modify
        if len(base_clean) > 4:
            suggestions.append(f"{base_clean[:4]}_{base_clean[4:]}")

        # Filter and return best suggestions
        valid_suggestions = []
        for suggestion in suggestions:
            if (
                len(suggestion) >= 3
                and len(suggestion) <= 50
                and re.match(r"^[a-z0-9._-]+$", suggestion)
            ):
                valid_suggestions.append(suggestion)

        return valid_suggestions[:count]

    def batch_analyze(self, usernames: List[str]) -> UsernameAnalytics:
        """
        Analyze a batch of usernames and return comprehensive analytics.

        Args:
            usernames: List of usernames to analyze

        Returns:
            UsernameAnalytics with comprehensive statistics
        """
        if not usernames:
            return UsernameAnalytics(
                total_usernames=0,
                average_length=0.0,
                length_distribution={},
                character_usage={},
                pattern_distribution={},
                common_prefixes=[],
                common_suffixes=[],
                reserved_attempts=0,
                change_frequency=0.0,
                most_recent=datetime.now(),
            )

        # Basic statistics
        lengths = [len(u) for u in usernames]
        total_usernames = len(usernames)
        average_length = sum(lengths) / total_usernames

        # Length distribution
        length_ranges = {
            "3-5": sum(1 for l in lengths if 3 <= l <= 5),
            "6-10": sum(1 for l in lengths if 6 <= l <= 10),
            "11-15": sum(1 for l in lengths if 11 <= l <= 15),
            "16-20": sum(1 for l in lengths if 16 <= l <= 20),
            "20+": sum(1 for l in lengths if l > 20),
        }

        # Character usage
        all_chars = "".join(usernames)
        character_usage = {
            "letters": len(re.findall(r"[a-z]", all_chars)),
            "numbers": len(re.findall(r"[0-9]", all_chars)),
            "special": len(re.findall(r"[^a-z0-9]", all_chars)),
        }

        # Pattern analysis
        pattern_counter = Counter()
        for username in usernames:
            patterns = self._detect_patterns(username)
            pattern_counter.update(patterns)

        # Common prefixes and suffixes
        prefixes = Counter()
        suffixes = Counter()

        for username in usernames:
            parts = username.split("_")
            if len(parts) > 1:
                prefixes[parts[0] + "_"] += 1
                suffixes["_" + parts[-1]] += 1

        return UsernameAnalytics(
            total_usernames=total_usernames,
            average_length=average_length,
            length_distribution=length_ranges,
            character_usage=character_usage,
            pattern_distribution=dict(pattern_counter.most_common(10)),
            common_prefixes=[p for p, _ in prefixes.most_common(5)],
            common_suffixes=[s for s, _ in suffixes.most_common(5)],
            reserved_attempts=0,  # Would need tracking over time
            change_frequency=0.0,  # Would need historical data
            most_recent=datetime.now(),
        )
