from dockit import *  # noqa: F401,F403
import shutil
import tempfile
from pathlib import Path
from gameright.doc.tasks import build_task
from dockit import TASKS_README, TaskCase
from task_lifecycle import TaskLifecycleCases
from task_refusals import TaskRefusalsCases
from task_owners import TaskOwnersCases
from task_index import TaskIndexCases


class TaskTests(TaskLifecycleCases, TaskRefusalsCases, TaskOwnersCases, TaskIndexCases, TaskCase):
    pass
