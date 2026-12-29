import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from tools.build import add_coverage, git, read_data, resolve
from tools.coverage_data import INVENTORY, join, parse

SERVER = '''schema_version = 1
api_version = "dev0-3"
operations = [
  { method="GET", path="/records/{record_id}", group="记录", summary="详情", doc="docs/api/records.md", deprecated=true },
  { method="DELETE", path="/records/{record_id}", group="记录", summary="删除", doc="docs/api/records.md", deprecated=false },
]
'''
PHONE = '''schema_version = 1
api_version = "dev0-3"
client_version = "1.1.0+263"
[[operations]]
method = "GET"
path = "/records/{id}"
status = "partial"
entrances = ["时间线", "自动：同步"]
limitations = ["只读"]
references = ["https://github.com/eupho-project/eupho-server/issues/173"]
description = "<script>not code</script>"
since = "1.0"
'''
PAGES = {'records': {'file': 'docs/api/records.md'}}


class CoverageTest(unittest.TestCase):
    def test_normalizes_parameters_not_methods_and_flags_stale_mappings(self):
        extra = '\n[[operations]]\nmethod="POST"\npath="/old"\nstatus="missing"'
        result = join(SERVER, PHONE + extra, PAGES)
        get, delete = result['operations']
        self.assertTrue(get['deprecated'])
        self.assertEqual(get['doc'], './records.html')
        self.assertEqual(get['support']['entrances'], ['时间线', '自动：同步'])
        self.assertEqual(delete['support']['status'], 'unknown')
        self.assertEqual([r['path'] for r in result['unmatched']], ['/old'])

    def test_rejects_inconsistent_sources_instead_of_publishing_partial_data(self):
        duplicate = PHONE.split('[[operations]]')[1].replace('{id}', '{other}')
        for invalid in [PHONE + '[[operations]]' + duplicate, PHONE.replace('dev0-3', 'dev0-2'),
                        PHONE.replace('partial', 'unknown'), PHONE.replace('/records', '/api/dev0-3/records'),
                        PHONE.replace('["只读"]', '[]'), PHONE.replace('"时间线", "自动：同步"', ''),
                        PHONE.replace('https://github.com/', 'javascript:'),
                        PHONE.replace('since =', 'typo ='), PHONE.replace('schema_version = 1', 'schema_version = true')]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                join(SERVER, invalid, PAGES)
        with self.assertRaisesRegex(ValueError, 'guide'):
            join(SERVER, PHONE, {})

    def test_missing_mapping_is_not_a_missing_feature(self):
        data = join(SERVER, None, PAGES)
        self.assertFalse(data['available'])
        self.assertTrue(all(r['support']['status'] == 'unknown' for r in data['operations']))

    def test_public_snapshot_and_data_boundaries(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        def snapshot(name, branch, path, text):
            repo = root / name
            repo.mkdir(exist_ok=True)
            if not (repo / '.git').exists():
                git(repo, 'init', '-q')
            (repo / path).parent.mkdir(exist_ok=True, parents=True)
            (repo / path).write_text(text)
            git(repo, 'add', '.')
            sha = git(repo, '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                      'commit-tree', git(repo, 'write-tree').strip(), '-m', 'test').strip()
            git(repo, 'update-ref', f'refs/heads/{branch}', sha)
            return sha

        server = snapshot('eupho', 'dev', INVENTORY, SERVER)
        self.enterContext(patch('tools.build.ROOT', root))
        source = root / 'coverage/phone.toml'
        source.parent.mkdir()
        source.write_text(PHONE)
        plan = resolve({}, root)
        dev = {'path': 'eupho/dev/', 'commit': server, 'pages': dict(PAGES), 'groups': {'HTTP API': ['api', 'records']}}
        folder = root / 'work/eupho/dev'
        folder.mkdir(parents=True)
        add_coverage(root / 'work', root, {'eupho': [dev]}, plan)
        self.assertEqual(dev['groups']['HTTP API'], ['api', 'client-coverage', 'records'])
        page = (folder / 'client-coverage.md').read_text()
        self.assertNotIn('<script>', page)
        data, = json.loads((folder / 'public' / dev['coverage']).read_text())
        self.assertEqual(data['name'], 'Phone')
        self.assertEqual(data['operations'][0]['support']['description'], '<script>not code</script>')
        source.write_text(PHONE + '\n')
        self.assertNotEqual(plan, resolve({}, root))
        with self.assertRaisesRegex(ValueError, 'changed since resolution'):
            add_coverage(root / 'work', root, {'eupho': [dev]}, plan)
        self.assertIsNone(read_data(root / 'eupho', server, 'missing.toml'))
        (root / 'eupho/link').symlink_to(INVENTORY)
        sha = snapshot('eupho', 'dev', INVENTORY, 'x' * 262145)
        for path in ['link', INVENTORY]:
            with self.assertRaises(ValueError):
                read_data(root / 'eupho', sha, path)

    def test_reviewed_mappings_validate_without_client_repository(self):
        from tools.build import client_snapshot
        for key in resolve({})['clients']:
            _, rows = parse(client_snapshot(key).decode('utf-8'), client=True)
            self.assertTrue(rows)
