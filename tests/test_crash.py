"""Force a process exit at a real checkpoint, then resume in a new service."""

import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import agent


class CrashRecovery(unittest.TestCase):
    def test_abrupt_process_exit(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            child = """
import agent,os,time,sys
from pathlib import Path
original=agent.change
def interrupt(folder,state,*args,**kwargs):
    result=original(folder,state,*args,**kwargs)
    if state=='CHECKPOINT':
        os._exit(42)
    return result
agent.change=interrupt
agent.create(Path(sys.argv[1]),'memories',[],[],None)
time.sleep(5)
"""
            res = subprocess.run([sys.executable, "-c", child, d], timeout=10)
            self.assertEqual(res.returncode, 42)
            folder = next(root.glob("job-*"))
            self.assertEqual(agent.status(folder)["state"], "PAUSED")
            self.assertEqual(agent.read(folder / "report")["verified"], 1)
            agent.launch(folder)
            for _ in range(100):
                s = agent.status(folder)
                if s["state"] in agent.STABLE:
                    break
                time.sleep(0.02)
            self.assertEqual(s["state"], "AWAITING_APPROVAL")
            self.assertEqual(s["report"]["verified"], 3)
            self.assertEqual(
                len([e for e in s["events"] if e["state"] == "CHECKPOINT"]), 2
            )
