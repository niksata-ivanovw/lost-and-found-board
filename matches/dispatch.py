import logging

from matches.tasks import find_matches, notify_alerts
logger = logging.getLogger(__name__)

def run_matching(post_id):
    for task in (find_matches, notify_alerts):
        try:
            task.delay(post_id)
        except Exception:
            logger.exception('Could not queue %s for post %s', task.name, post_id)