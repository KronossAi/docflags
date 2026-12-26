import json, tempfile, subprocess, sys, unittest, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class PlaygroundBuilderTests(unittest.TestCase):
    def wheel(self,root,bad=False):
        name='docflags-1.3.0.dev0-py3-none-any.whl';p=root/name;dist='docflags-1.3.0.dev0.dist-info/'
        with zipfile.ZipFile(p,'w') as z:
            for k in ('docflags.py','docflags_presets.py','docflags_review.py'):z.writestr(k,'# dummy')
            for k in ('WHEEL','entry_points.txt','top_level.txt','RECORD','licenses/LICENSE'):z.writestr(dist+k,'')
            z.writestr(dist+'METADATA','Name: docflags\nVersion: 1.3.0.dev0\n')
            if bad:z.writestr('../outside','never extract')
        return p
    def run_builder(self,wheel,out,*args):
        return subprocess.run([sys.executable,str(ROOT/'tools/build_playground.py'),'--wheel',str(wheel),'--output-dir',str(out),*args],capture_output=True,text=True)
    def test_exact_package_and_index_metadata(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);p=self.wheel(root);out=root/'preview';r=self.run_builder(p,out);self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual((out/'assets'/p.name).read_bytes(),p.read_bytes());self.assertEqual(json.loads((out/'playground-config.json').read_text())['version'],'1.3.0.dev0')
            self.assertIn('DocFlags',(out/'llms.txt').read_text());self.assertIn('github.io/docflags/',(out/'sitemap.xml').read_text())
    def test_invalid_archive_and_mismatched_remote_filename_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);p=self.wheel(root,bad=True);r=self.run_builder(p,root/'out');self.assertNotEqual(r.returncode,0);self.assertIn('unsafe',r.stderr)
            p=self.wheel(root);r=self.run_builder(p,root/'out','--wheel-url','https://files.pythonhosted.org/packages/example/wrong.whl');self.assertNotEqual(r.returncode,0);self.assertIn('exact',r.stderr)

    def test_expanded_catalog_budget_is_bounded_per_member_and_total(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            for modules,size,expected in [(3,1536*1024,True),(1,2*1024*1024+1,False),(5,1800*1024,False)]:
                p=self.wheel(root)
                with zipfile.ZipFile(p,'a',compression=zipfile.ZIP_DEFLATED) as z:
                    for i in range(modules):z.writestr(f'docflags_extra_{i}.py',b'#'*size)
                r=self.run_builder(p,root/f'out-{modules}')
                self.assertEqual(r.returncode==0,expected,r.stderr)
                if not expected:self.assertIn('unsafe wheel member count or size',r.stderr)
