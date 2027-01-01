import contextlib, io, plistlib, tempfile, unittest
from pathlib import Path
import tool
import update as U

MINE, SAMPLE = 'examples/my-config.plist', 'examples/new-sample.plist'


def run(*a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = tool.main(list(a))
    return code, out.getvalue()


class Compare(unittest.TestCase):
    def setUp(self):
        self.mine, self.sample = U.load(MINE), U.load(SAMPLE)
        self.rows = [(w, p) for w, p, *_ in U.compare(self.mine, self.sample)]

    def test_finds_all(self):
        self.assertEqual(sorted(self.rows, key=str), sorted([('new', ('Booter', 'Quirks', 'ResizeAppleGpuBars')), ('new', ('Misc', 'Security', 'SecureBootModel')), ('gone', ('Misc', 'Boot', 'ConsoleMode')), ('gone', ('UEFI', 'Quirks', 'RequestBootVarRouting')), ('type', ('UEFI', 'Drivers', 0)), ('type', ('UEFI', 'Drivers', 1))], key=str))

    def test_own_values_stay(self):
        new = U.merge(self.mine, self.sample)
        self.assertIs(new['Booter']['Quirks']['DevirtualiseMmio'], True)
        self.assertEqual(new['Misc']['Security'], {'Vault': 'Optional', 'SecureBootModel': 'Default'})
        self.assertEqual(new['DeviceProperties'], self.mine['DeviceProperties'])
        self.assertIn('ConsoleMode', new['Misc']['Boot'])
        self.assertNotIn('ResizeAppleGpuBars', self.mine['Booter']['Quirks'])

    def test_remove_old(self):
        new = U.merge(self.mine, self.sample, remove=True)
        self.assertEqual({w for w, *_ in U.compare(new, self.sample)}, {'type'})

    def test_same_file(self):
        self.assertEqual(list(U.compare(self.sample, self.sample)), [])

    def test_new_key_in_list_entries_is_neutral(self):
        self.mine['UEFI']['Drivers'] = [{'Arguments': '', 'Comment': '', 'Enabled': True, 'Path': 'HfsPlus.efi'}]
        self.sample['UEFI']['Drivers'][0]['LoadEarly'] = True
        self.assertIs(U.merge(self.mine, self.sample)['UEFI']['Drivers'][0]['LoadEarly'], False)

    def test_true_is_not_a_number(self):
        self.mine['Booter']['Quirks']['AvoidRuntimeDefrag'] = 1
        self.assertIn(('type', ('Booter', 'Quirks', 'AvoidRuntimeDefrag')), [(w, p) for w, p, *_ in U.compare(self.mine, self.sample)])


class Commands(unittest.TestCase):
    def test_report(self):
        code, text = run(MINE, SAMPLE)
        self.assertEqual(code, 1)
        for part in ('ResizeAppleGpuBars = -1', "ConsoleMode (yours: 'Max')", 'String now, Dictionary needed'):
            self.assertIn(part, text)
        self.assertEqual(run(SAMPLE, SAMPLE)[0], 0)

    def test_many_entries_become_one_line(self):
        rows = [('new', ('UEFI', 'Drivers', i, 'HideVerbose'), None, False) for i in range(9)]
        self.assertEqual(list(tool.lines('new', rows, {})), ['UEFI > Drivers > each of 9 entries > HideVerbose = false'])

    def test_output_never_overwrites(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, 'new.plist')
            self.assertIn('2 points are left', run(MINE, SAMPLE, '-o', str(p), '--remove-old')[1])
            before = p.read_bytes()
            with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
                tool.main([MINE, SAMPLE, '-o', str(p)])
            self.assertEqual(p.read_bytes(), before)

    def test_wrong_files(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, 'x.plist')
            for data in (b'junk', plistlib.dumps({'a': 1}), plistlib.dumps([1])):
                p.write_bytes(data)
                with self.assertRaises(SystemExit):
                    tool.main([str(p), SAMPLE])


if __name__ == '__main__':
    unittest.main()
