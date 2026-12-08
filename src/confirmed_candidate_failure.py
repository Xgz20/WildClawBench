"""Validate operator-confirmed zero receipts without substituting judge evidence."""

SCHEMA = 'wildclawbench.confirmed-candidate-failure/v1'
METHOD = 'confirmed_candidate_failure'


def verify(receipt, *, task_id, attempt_id, version):
    scores = receipt.get('scores') or {}
    value = scores.get('overall_score')
    if (receipt.get('schema') != SCHEMA or receipt.get('task_id') != task_id
            or receipt.get('execution_attempt_id') != attempt_id or receipt.get('execution_version') != version
            or type(value) not in (int, float) or value != 0
            or (scores.get('_grading') or {}).get('protocol') != METHOD
            or not receipt.get('reason') or not receipt.get('confirmed_at')
            or type(receipt.get('confirmed_by')) is not int):
        raise ValueError('REPORT_CANDIDATE_FAILURE_RECEIPT_INVALID')
    return 0
