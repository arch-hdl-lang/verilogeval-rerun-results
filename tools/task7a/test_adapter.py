"""No-model regression checks for the new integration boundaries."""
import json, os, shutil, subprocess, unittest
from pathlib import Path
from unittest.mock import patch
import adapter as a

class AdapterTests(unittest.TestCase):
    def setUp(self):
        a.configure()
        self.base=a.BASE/'preflight/build/unit-tests'
        self.base.mkdir(parents=True,exist_ok=True)
    def test_repair_cap_and_resume(self):
        rec=a.records()[0]; lane=a.d.LANES['sv-symmetrized']
        rd=self.base/'sv-symmetrized/run1'
        if rd.exists(): shutil.rmtree(rd)
        calls=[]
        def attempt(lane,lane_name,rd,rec,n,sandbox,feedback,dry_run):
            calls.append(n); adir=rd/rec['id']/f'attempt_{n:02d}'; adir.mkdir(parents=True)
            (adir/'TopModule.sv').write_text('module TopModule(output zero); assign zero=1; endmodule\n')
            return {'attempt':n,'usage':dict(input_tokens=1,output_tokens=1,cache_creation_input_tokens=None,cache_read_input_tokens=0),
                    'agent_wall_s':0,'tool_calls':[], 'artifact_completion':{'followups_used':2,'raw_check':'missing','final_check':'valid'}}
        def gate(lane,rec,adir):
            (adir/'gate').mkdir(); (adir/'gate/feedback.txt').write_text('failed')
            return {'status':'fail','seed_results':'fail','seeds':'','row':{'problem':rec['id'],'sim_result':'fail'},'gate_wall_s':0,'log':'failed'}
        with patch.object(a.d,'run_attempt',attempt),patch.object(a.d,'gate_attempt',gate):
            final=a.d.run_problem(lane,'sv-symmetrized',rd,1,rec,False,False)
            self.assertEqual(calls,[1,2,3,4,5]);self.assertFalse(final['passed'])
            self.assertEqual(final['row']['attempts'],4);self.assertEqual(final['row']['artifact_followups'],10)
            self.assertIsNone(final['row']['cache_write'])
            again=a.d.run_problem(lane,'sv-symmetrized',rd,1,rec,False,True)
            self.assertEqual(again,final);self.assertEqual(len(calls),5)
    def test_store_repetition_isolation(self):
        homes=[a.d.learning_home(self.base/'arch-full'/f'run{i}') for i in (1,2,3)]
        self.assertEqual(len(set(homes)),3)
        before=a.d.learn_store_fingerprint()
        for home in homes:
            if home.exists():shutil.rmtree(home)
            self.assertFalse((home/'.arch/learn').exists())
            env=dict(os.environ,ARCH_LEARN_HOME=str(home),ARCH_LEARN_AUDIT=str(home.parent/'audit.jsonl'))
            p=subprocess.run([str(a.d.LEARN_ROUTER),'--version'],env=env,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue((home/'.arch/learn/.router.lock').exists())
        self.assertEqual(a.d.learn_store_fingerprint(),before)
        env=dict(os.environ,ARCH_LEARN_HOME=str(Path.home()))
        p=subprocess.run([str(a.d.LEARN_ROUTER),'--version'],env=env,capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0)
    def test_arch_gate(self):
        rec=a.records()[0];adir=self.base/'arch-smoke';adir.mkdir(exist_ok=True)
        shutil.copy2(a.ROOT/'artifacts/arch/runs/arch/Prob001_zero/Prob001_zero.arch',adir/'TopModule.arch')
        result=a.gate_attempt(a.d.LANES['arch-noretrieval'],rec,adir)
        self.assertEqual(result['status'],'pass',result['log'])
    def test_frozen_prompt(self):
        rec=a.records()[0]
        for lane in a.d.LANES.values():
            prompt=a.d.build_prompt(lane,rec,1,None)
            self.assertIn(rec['prompt'].rstrip(),prompt)
            self.assertTrue(prompt.startswith((a.FROZEN/'prompts'/lane['preamble']).read_text().rstrip().replace('<TOP>','TopModule')))
    def test_transform_logging(self):
        source=self.base/'transform.sv';target=self.base/'adapted.sv'
        source.write_text('module TopModule(input a, output reg y);\nalways_comb begin unique if (a) y=1; else y=0; end\n// synopsys translate_off\nassert property (a);\n// synopsys translate_on\nendmodule\n')
        changes=a.adapted_source(source,target,a.d.LANES['sv-symmetrized'],a.records()[0])
        self.assertEqual([c['name'] for c in changes if c['fired']],['strip_translate_off_regions','strip_unsupported_if_qualifiers'])
        p=subprocess.run(['iverilog','-g2012','-s','TopModule','-o',str(self.base/'transform.ivvp'),str(target)],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)

if __name__=='__main__':unittest.main(verbosity=2)
