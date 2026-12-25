"""Check every new kubectl and Helm leaf and explicit option spelling."""
import json
from pathlib import Path
import unittest

from docflags import source_lint
from docflags_presets import load_preset
from docflags_kubehelm_presets import KUBEHELM_COMMANDS,KUBEHELM_ROUTES
from tools.capture_kubehelm_catalog import rows_and_flags,merge_global


class KubeHelmExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((Path(__file__).parent.parent/'fixtures/presets/kubehelm-expanded-provenance.json').read_text())

    def test_inventory_and_all_option_declarations(self):
        total=0
        for name,family,count,leaves in [('kubectl-1.35','kubectl',66,95),('helm-3.17.3','cobra',27,48)]:
            proof=self.proof[name];specs=load_preset(name)
            self.assertEqual(len(proof['canonical_leaves']),leaves)
            self.assertEqual(set(KUBEHELM_COMMANDS[name]),set(proof['canonical_leaves'])-set(proof['preserved_existing']))
            self.assertEqual(len(KUBEHELM_COMMANDS[name]),count)
            if family=='kubectl':global_flags,_=rows_and_flags('Options:\n'+'\n'.join('    '+r for r in proof['global_declarations']),family)
            for command,row in proof['new_commands'].items():
                with self.subTest(command=command):
                    local,_=rows_and_flags('Options:\n'+'\n'.join('    '+r+('  description' if family=='cobra' else '') for r in row['declarations']),family)
                    flags=merge_global(local,global_flags) if family=='kubectl' else local
                    flags.update({k:tuple(v) for k,v in row['hidden'].items()})
                    self.assertEqual(specs[tuple(command.split())],flags)
                    self.assertEqual(len(flags),row['option_spellings']);total+=len(flags)
                    self.assertEqual(KUBEHELM_ROUTES[name][command].split(),row['prefix_global_spellings'])
        self.assertEqual(total,3538)

    def test_every_leaf_rejects_an_unknown_literal_option(self):
        sentinel='--docflags-test-nonexistent-flag'
        for name,commands in KUBEHELM_COMMANDS.items():
            specs=load_preset(name);doc='```bash\n'+'\n'.join(cmd+' '+sentinel for cmd in commands)+'\n```\n'
            for mode in ('conservative','structured'):
                findings,matched=source_lint(doc,specs,shell_mode=mode)
                self.assertEqual(matched,len(commands))
                self.assertEqual([(x['command'],x['flag']) for x in findings],[(cmd,sentinel) for cmd in commands])

    def test_real_options_global_shadowing_and_payload(self):
        kube=load_preset('kubectl-1.35');helm=load_preset('helm-3.17.3')
        valid=[(kube,['kubectl create job demo --image=busybox --dry-run=client -o yaml',
                      'kubectl --namespace test auth can-i get pods',
                      'kubectl set image deployment/demo app=nginx --field-manager=docflags',
                      'kubectl config set-cluster demo --server https://example.invalid --embed-certs',
                      'kubectl alpha kuberc view --kuberc example.yaml',
                      'kubectl debug demo --image=busybox -- echo --remote-payload']),
               (helm,['helm show chart example/chart','helm registry login example.invalid --username demo --password-stdin',
                      'helm --namespace test get notes demo','helm dependency list chart','helm repo remove example'])]
        for specs,examples in valid:
            findings,matched=source_lint('```bash\n'+'\n'.join(examples)+'\n```\n',specs,shell_mode='structured')
            self.assertEqual(findings,[]);self.assertEqual(matched,len(examples))
        findings,matched=source_lint('```bash\nkubectl set image deployment/demo app=nginx --record=false\n```\n',kube,shell_mode='structured')
        self.assertEqual(matched,1);self.assertEqual(findings,[])
        self.assertEqual(kube[('kubectl','autoscale')]['--cpu-percent'],('--cpu-percent',True))
        self.assertEqual(helm[('helm','version')]['-c'],('--client',False))
        flags=kube[('kubectl','config','set-cluster')]
        self.assertNotIn('-s',flags);self.assertEqual(flags['--server'],('--server',True))
        self.assertNotIn('--server',kube.routes[('kubectl','config','set-cluster')][1])
        self.assertFalse(kube[('kubectl','create','job')]['--dry-run'][1])
        self.assertNotIn(('kubectl','arbitrary-plugin'),kube)


if __name__=='__main__':unittest.main()
