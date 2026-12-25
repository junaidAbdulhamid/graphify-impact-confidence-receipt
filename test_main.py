import copy,json,pathlib,subprocess,sys,tempfile,unittest
from main import audit
ROOT=pathlib.Path(__file__).parent
DEMO=json.loads((ROOT/"demo.json").read_text())
def run(data):
    with tempfile.TemporaryDirectory() as d:
        f=pathlib.Path(d)/"fixture.json"
        f.write_text(data if isinstance(data,str) else json.dumps(data))
        return subprocess.run([sys.executable,str(ROOT/"main.py"),str(f)],capture_output=True,text=True)
def rows(data):
    return {r["node"]:r for r in audit(data)["rows"]}
class Tests(unittest.TestCase):
    def test_demo_cli(self):
        p=run(DEMO)
        self.assertEqual(p.returncode,1)
        o=json.loads(p.stdout)
        self.assertEqual(o["snapshot_counts"],{"EXTRACTED_PATH":3,"INFERRED_PATH":2,"NO_RECORDED_PATH":1})
    def test_prefers_extracted_longer(self):
        r=rows(DEMO)["checkout"]
        self.assertEqual(r["classification"],"EXTRACTED_PATH")
        self.assertEqual([e["callee"] for e in r["path"]],["basket","price_math"])
    def test_inferred_propagates(self):
        self.assertEqual(rows(DEMO)["admin"]["classification"],"INFERRED_PATH")
    def test_unreachable(self):
        r=rows(DEMO)["newsletter"]
        self.assertEqual((r["classification"],r["path"]),("NO_RECORDED_PATH",None))
    def test_stale(self):
        x=copy.deepcopy(DEMO);x["review_revision"]="bakery-v8"
        p=run(x); self.assertEqual(p.returncode,1)
        self.assertTrue(all(r["classification"]=="STALE_GRAPH" for r in json.loads(p.stdout)["rows"]))
    def test_ready(self):
        x=copy.deepcopy(DEMO);x["edges"]=[e for e in x["edges"] if e["confidence"]=="EXTRACTED"]
        self.assertEqual(run(x).returncode,0)
    def test_order_independent(self):
        x=copy.deepcopy(DEMO);x["edges"].reverse();x["nodes"].reverse()
        self.assertEqual(audit(DEMO),audit(x))
    def test_duplicate_edge(self):
        x=copy.deepcopy(DEMO);x["edges"].append(x["edges"][0]);self.assertEqual(run(x).returncode,2)
    def test_bad_endpoint(self):
        x=copy.deepcopy(DEMO);x["edges"][0]["caller"]="missing";self.assertEqual(run(x).returncode,2)
    def test_malformed(self):
        for d in ("{",'{"nodes":[],"nodes":[]}',[], {"graph_revision":[]},dict(DEMO,changed=[]),dict(DEMO,nodes=["x",[]])):
            with self.subTest(d=d):
                p=run(d);self.assertEqual(p.returncode,2,p.stderr);self.assertNotIn("Traceback",p.stderr)
    def test_empty_graph(self):
        x=dict(DEMO,nodes=["price_math"],edges=[])
        self.assertEqual(audit(x)["rows"],[])
        self.assertEqual(run(x).returncode,0)
    def test_cycle(self):
        self.assertEqual(len(rows(DEMO)["checkout"]["path"]),2)
if __name__=="__main__":unittest.main()
