"""Did each Mac build of a Release run get a machine?  (Used by .github/workflows/release.yml, job macos-status.)

Reads the run's Mac jobs (a JSON list from the jobs API) and prints one word:
  built       every Mac job passed
  no-machine  every Mac job that didn't pass was one GitHub gave no machine to: it ended "cancelled" without a
              runner and without running a step ("not acquired by Runner of type hosted")
  failed      anything else: a Mac build broke, or was stopped, or there were no Mac jobs at all
needs.macos.result can't tell no-machine from failed: it calls both a failure.
"""
import json
import sys


def got_no_machine(job):
    return (job.get("conclusion") == "cancelled" and not job.get("runner_id")
            and not any(step.get("conclusion") for step in job.get("steps") or []))


def status(jobs):
    if not jobs:
        return "failed"
    if all(job.get("conclusion") == "success" for job in jobs):
        return "built"
    if all(job.get("conclusion") == "success" or got_no_machine(job) for job in jobs):
        return "no-machine"
    return "failed"


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(status(json.load(f)))
