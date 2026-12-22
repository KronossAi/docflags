"""Container commands must not be linted against Docker CLI options."""
import unittest

from docflags import parse_help, source_lint


class DockerPayloadTests(unittest.TestCase):
    def lint(self, examples, prefixes):
        flags = parse_help("Flags:\n  -e, --env string   Environment\n"
                           "      --rm           Remove container\n"
                           "      --privileged   Run in privileged mode\n")
        specs = {tuple(cmd.split()): flags for cmd in prefixes}
        text = "```bash\n" + "\n".join(examples) + "\n```\n"
        return source_lint(text, specs)

    def test_run_payload_with_observed_repository_examples(self):
        found, matched = self.lint([
            "docker run --rm --privileged lscr.io/linuxserver/qemu-static --reset",
            "docker run --privileged --rm tonistiigi/binfmt --install all",
        ], ["docker run"])
        self.assertEqual((found, matched), ([], 2))

    def test_exec_and_container_aliases(self):
        found, matched = self.lint([
            "docker exec pds goat pds admin account create --admin-password example",
            "docker container exec pds app --admin-password example",
            "docker container run --rm example/image app --install",
        ], ["docker exec", "docker container exec", "docker container run"])
        self.assertEqual((found, matched), ([], 3))

    def test_option_before_image_still_checked(self):
        found, matched = self.lint([
            "docker run --env EXAMPLE=1 --not-a-docker-flag image app",
            "docker exec -e EXAMPLE=1 --missing pds app",
        ], ["docker run", "docker exec"])
        self.assertEqual(matched, 2)
        self.assertEqual([x["flag"] for x in found], ["--not-a-docker-flag", "--missing"])

    def test_unrelated_commands_still_check_flags_after_positionals(self):
        found, matched = self.lint(["docker build . --bad-flag"], ["docker build"])
        self.assertEqual(matched, 1)
        self.assertEqual([x["flag"] for x in found], ["--bad-flag"])
