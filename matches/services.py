import re

WORDS_RE = re.compile(r'\w{3,}', re.UNICODE)

class ScoringRule:
    max_points = 0

    def score(self, lost, found):
        raise NotImplementedError

class SharedTagsRule(ScoringRule):
    max_points = 40
    points_per_tag = 15

    def score(self, lost, found):
        lost_tags = {tag.pk for tag in lost.tags.all()}
        found_tags = {tag.pk for tag in found.tags.all()}
        shared = len(lost_tags & found_tags)
        return min(shared * self.points_per_tag, self.max_points)

class TitleWordsRule(ScoringRule):
    max_points = 30

    @staticmethod
    def _words(text):
        return set(WORDS_RE.findall(text.lower()))

    def score(self, lost, found):
        lost_words = self._words(lost.title)
        found_words = self._words(found.title)
        if not lost_words or not found_words:
            return 0
        overlap = len(lost_words & found_words) / min(len(lost_words), len(found_words))
        return round(overlap * self.max_points)

class DateProximityRule(ScoringRule):
    max_points = 30
    steps = ((1, 30), (3, 20), (7,10))

    def score(self, lost, found):
        days = abs((lost.event_date - found.event_date).days)
        for limit, points in self.steps:
            if days <= limit:
                return points
        return 0

class MatchScorer:
    threshold = 40

    def __init__(self, rules=None):
        self.rules = rules or [SharedTagsRule(), TitleWordsRule(), DateProximityRule()]

    def score(self, lost, found):
        return min(sum(rule.score(lost, found) for rule in self.rules), 100)

    def is_match(self, score):
        return score >= self.threshold