import json, os, pathlib, sqlite3, subprocess, sys, tempfile, time, unittest
from unittest.mock import patch
from core import defaults
import task_queue as q


class DurableQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.work = self.root / "project"
        self.work.mkdir()
        self.cfg = {**defaults(), "roots":[str(self.work)],
                    "allow_jobs":True, "allow_local_agent":True}
        self.env = patch.dict(os.environ, {"FRD_TASK_DB":str(self.root/"tasks.sqlite3")})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.config = patch("task_queue.load", return_value=self.cfg)
        self.config.start()
        self.addCleanup(self.config.stop)
        self._original = q.db_path()

    def test_default_disable_model(self):
        self.cfg["allow_local_agent"] = False
        with self.assertRaises(PermissionError):
            q.submit("agent", str(self.work), prompt="hello", model="local")

    def test_workspace_restriction(self):
        with self.assertRaises(PermissionError):
            q.submit("recipe", str(self.root), recipe="python_compile")

    def test_recipe_survives_reopen(self):
        t = q.submit("recipe", str(self.work), recipe="python_compile")
        self.assertEqual(t["state"], "queued")
        result = q.run_one()
        self.assertEqual(result["state"], "succeeded",result)
        self.assertEqual(result["model_calls"],0)
        self.assertEqual(q.fetch(t["id"])["state"],"succeeded")
        self.assertGreaterEqual(len(q.task_events(t["id"])),3)

    def test_idempotent_submission(self):
        one=q.submit("recipe",str(self.work),recipe="python_compile",key="same-request")
        two=q.submit("recipe",str(self.work),recipe="python_compile",key="same-request")
        self.assertEqual(one["id"],two["id"])
        self.assertEqual(len(q.list_tasks()),1)

    def test_mutating_tool_waits_for_local_approval(self):
        responses=[
          {"role":"assistant","tool_calls":[{"function":{"name":"write_text_file","arguments":{
              "path":str(self.work/"new.txt"),"text":"changed"}}}],"content":""},
          {"role":"assistant","content":"No changes were made."}]
        t=q.submit("agent",str(self.work),prompt="Create a file",model="test")
        with patch("task_queue._model_response",side_effect=responses) as agent:
            first=q.run_one()
            self.assertEqual(first["state"],"waiting_approval")
            self.assertFalse((self.work/"new.txt").exists())
            with self.assertRaises(ValueError):
                q.approve("unknown",True)
            q.approve(t["id"],False)
            second=q.run_one()
            self.assertEqual(second["state"],"succeeded")
            self.assertFalse((self.work/"new.txt").exists())
            self.assertEqual(second["model_calls"],2)
            self.assertEqual(agent.call_count,2)

    def test_even_approved_action_rechecks_permission(self):
        response={"role":"assistant","tool_calls":[{"function":{"name":"write_text_file","arguments":{
            "path":str(self.work/"new.txt"),"text":"changed"}}}],"content":""}
        t=q.submit("agent",str(self.work),prompt="Create a file",model="test")
        with patch("task_queue._model_response",side_effect=[
            response, {"role":"assistant","content":"Permission prevented the write."}]):
            self.assertEqual(q.run_one()["state"],"waiting_approval")
            q.approve(t["id"],True)
            self.assertEqual(q.run_one()["state"],"succeeded")
            self.assertFalse((self.work/"new.txt").exists())

    def test_read_only_tool_executes_without_approval(self):
        t=q.submit("agent",str(self.work),prompt="Check workspace",model="test")
        responses=[
          {"role":"assistant","tool_calls":[{"function":{
              "name":"list_directory","arguments":{"path":str(self.work)}}}],"content":""},
          {"role":"assistant","content":"Workspace inspected."}]
        with patch("task_queue._model_response",side_effect=responses):
            result=q.run_one()
            self.assertEqual(result["state"],"succeeded")
            self.assertEqual(result["model_calls"],2)

    def test_recovery_of_expired_claim(self):
        t=q.submit("recipe",str(self.work),recipe="python_compile")
        claimed=q.claim()
        self.assertEqual(claimed["state"],"running")
        with q.connect() as db:
            db.execute("UPDATE tasks SET lease_until=? WHERE id=?",(time.time()-10,t["id"]))
        recovered=q.run_one()
        self.assertEqual(recovered["state"],"succeeded")
        self.assertEqual(recovered["attempts"],2)

    def test_cancelled_never_claimed(self):
        t=q.submit("recipe",str(self.work),recipe="python_compile")
        q.cancel(t["id"])
        self.assertEqual(q.fetch(t["id"])["state"],"cancelled")
        self.assertIsNone(q.run_one())

    def test_cli_lists_after_reopen(self):
        q.submit("recipe",str(self.work),recipe="python_compile")
        p=subprocess.run([sys.executable,str(pathlib.Path(__file__).parent/"queue_cli.py"),"list"],
                         capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(json.loads(p.stdout)),1)

    def test_remote_queue_is_off_by_default(self):
        from core import action
        a={"kind":"recipe","recipe":"python_compile","workspace":str(self.work)}
        with self.assertRaises(PermissionError):
            action("queue_submit",a,self.cfg)
        self.cfg["allow_remote_queue"]=True
        accepted=action("queue_submit",a,self.cfg)
        self.assertEqual(accepted["state"],"queued")
        self.assertEqual(action("queue_status",{"id":accepted["id"]},self.cfg)["state"],"queued")
        self.assertTrue(action("queue_list",{},self.cfg)["tasks"])

    def test_mcp_queue_cannot_see_other_workspace(self):
        from core import action
        t=q.submit("recipe",str(self.work),recipe="python_compile")
        denied={**self.cfg,"roots":[str(self.root/"elsewhere")]}
        with self.assertRaises(PermissionError):
            action("queue_status",{"id":t["id"]},denied)
        self.assertEqual(action("queue_list",{},denied)["tasks"],[])

    def test_approved_write_checkpoint_is_recorded(self):
        self.cfg["allow_write"]=True
        response={"role":"assistant","tool_calls":[{"function":{"name":"write_text_file",
                 "arguments":{"path":str(self.work/"checkpoint.txt"),"text":"done"}}}],"content":""}
        t=q.submit("agent",str(self.work),prompt="Write checkpoint",model="test")
        with patch("task_queue._model_response",side_effect=[
             response,{"role":"assistant","content":"Verified."}]):
            self.assertEqual(q.run_one()["state"],"waiting_approval")
            q.approve(t["id"],True)
            self.assertEqual(q.run_one()["state"],"succeeded")
        self.assertEqual((self.work/"checkpoint.txt").read_text(),"done")
        names={x["event"] for x in q.task_events(t["id"])}
        self.assertIn("side_effect_started",names)
        self.assertIn("side_effect_recorded",names)

    def test_crash_after_side_effect_start_is_not_replayed(self):
        t=q.submit("agent",str(self.work),prompt="Write checkpoint",model="test")
        pending={"name":"write_text_file","arguments":{
            "path":str(self.work/"sensitive.txt"),"text":"NO"},"decision":"executing"}
        claimed=q.claim()
        with q.connect() as db:
            db.execute("UPDATE tasks SET pending=?,lease_until=? WHERE id=?",
                       (json.dumps(pending),time.time()-5,t["id"]))
        self.assertIsNone(q.run_one())
        self.assertEqual(q.fetch(t["id"])["state"],"failed")
        self.assertFalse((self.work/"sensitive.txt").exists())

    def test_crashed_python_tests_never_rerun(self):
        self.cfg["allow_test_execution"]=True
        t=q.submit("recipe",str(self.work),recipe="python_tests")
        q.claim()
        with q.connect() as db:
            db.execute("UPDATE tasks SET lease_until=? WHERE id=?",
                       (time.time()-5,t["id"]))
        self.assertIsNone(q.run_one())
        self.assertEqual(q.fetch(t["id"])["state"],"failed")

if __name__=="__main__":
    unittest.main(verbosity=2)
