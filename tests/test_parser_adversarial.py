import random, string, unittest
from docflags import source_lint, tokenize, parse_help
from docflags_shell import command_segments, OPAQUE
from docflags_presets import load_preset

class AdversarialParserTests(unittest.TestCase):
    def test_both_modes_never_lint_multiline_literal_data(self):
        spec=load_preset('gh-2.108.0')
        for mode in ('conservative','structured'):
            for body in ('cat <<EOF\ngh pr list --reviewers\nEOF',
                         "printf '%s\ngh pr list --reviewers\n'", 
                         'echo $(printf \"x\"\ngh pr list --reviewers\n)'):
                with self.subTest(mode=mode,body=body):
                    self.assertEqual(source_lint('```bash\n'+body+'\n```',spec,shell_mode=mode),([],0))
        # Ordinary complete quotes don't suppress later real examples.
        text='```bash\necho "literal (a)"\ngh pr list --reviewers\n```'
        self.assertEqual(source_lint(text,spec)[0][0]['line'],3)
        for mode in ('conservative','structured'):
            text='```bash\necho $(pwd)\ngh pr list --reviewers\n```'
            self.assertEqual(source_lint(text,spec,shell_mode=mode)[0][0]['line'],3)
            text='```bash\nPORT(S) AGE\ngh pr list --reviewers\n```'
            self.assertEqual(source_lint(text,spec,shell_mode=mode)[0][0]['line'],3)
    def test_simple_heredoc_resumes_only_after_exact_literal_end(self):
        p=load_preset('gh-2.108.0')
        for mode in ('conservative','structured'):
            for header,delimiter in (("cat <<EOF","EOF"),("cat <<'EOF'","EOF"),("cat <<-EOF","\tEOF")):
                text='```bash\n'+header+'\ngh pr list --reviewers\n'+delimiter+'\ngh pr list --reviewers\n```'
                found,n=source_lint(text,p,shell_mode=mode)
                self.assertEqual(n,1)
                self.assertEqual([x['line'] for x in found],[5])
            text='```bash\ncat <<EOF <<OTHER\nEOF\ngh pr list --reviewers\nOTHER\ngh pr list --reviewers\n```'
            self.assertEqual(source_lint(text,p,shell_mode=mode),([],0))
            text='```bash\ncat <<EOF#word\nEOF\ngh pr list --reviewers\n```'
            self.assertEqual(source_lint(text,p,shell_mode=mode),([],0))
    def test_bounds_and_deterministic_fuzz(self):
        rng=random.Random(38491)
        alphabet=string.ascii_letters+string.digits+"-'\"$`\\|&<>;#(){}[]~ \t\n\r\0"
        spec=load_preset('gh-2.108.0')
        for _ in range(1000):
            text=''.join(rng.choices(alphabet,k=rng.randrange(0,200)))
            self.assertEqual(command_segments(text),command_segments(text))
            self.assertEqual(tokenize(text),tokenize(text))
            for dynamic in (False,True):
                result=source_lint('```bash\n'+text+'\n```\n',spec,shell_mode='structured',quoted_variables=dynamic,strict_options=True)
                self.assertTrue(all(OPAQUE not in x['flag'] for x in result[0]))
        self.assertEqual(tokenize('x'*16385),[])
        self.assertEqual(command_segments('x'*16385),[])
        with self.assertRaisesRegex(ValueError,'line longer'):
            parse_help('FLAGS\n  --oversized '+('x'*20000)+'\n  --real  Real flag\n')
