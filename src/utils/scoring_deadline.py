"""A shared, monotonic budget for one independent CLI scoring round."""
from contextvars import ContextVar
import subprocess
from time import monotonic


class ScoringRoundTimeout(TimeoutError):
    pass


class ScoringDeadline:
    def __init__(self, timeout_seconds):
        self.timeout_seconds = timeout_seconds
        self.started = monotonic()
        self.stage = 'prepare'
        self.review_batch = None
        self.review_batches_completed = 0
        self.last_judge_call = None

    def remaining(self):
        return self.started + self.timeout_seconds - monotonic()

    def check(self):
        if self.remaining() <= 0:
            raise ScoringRoundTimeout('CLI_SCORING_ROUND_TIMEOUT')

    def receipt(self):
        return {
            'schema': 'wildclawbench.cli-scoring-timeout/v1',
            'timeout_seconds': self.timeout_seconds,
            'stage': self.stage,
            'rule_review_batch': self.review_batch,
            'rule_review_batches_completed': self.review_batches_completed,
            'last_judge_call': self.last_judge_call,
        }


scoring_deadline = ContextVar('cli_scoring_deadline', default=None)


def mark_scoring_stage(stage):
    deadline = scoring_deadline.get()
    if deadline is not None:
        deadline.check()
        deadline.stage = stage


def limit_scoring_timeout(seconds=None):
    deadline = scoring_deadline.get()
    if deadline is None:
        return seconds
    remaining = deadline.remaining()
    if remaining <= 0:
        raise ScoringRoundTimeout('CLI_SCORING_ROUND_TIMEOUT')
    return remaining if seconds is None else min(seconds, remaining)


def run_scoring_subprocess(*args, timeout=None, **kwargs):
    limit = limit_scoring_timeout(timeout)
    if limit is None:
        return subprocess.run(*args, **kwargs)
    try:
        return subprocess.run(*args, timeout=limit, **kwargs)
    except subprocess.TimeoutExpired as exc:
        if scoring_deadline.get() is not None and limit != timeout:
            raise ScoringRoundTimeout('CLI_SCORING_ROUND_TIMEOUT') from exc
        raise
