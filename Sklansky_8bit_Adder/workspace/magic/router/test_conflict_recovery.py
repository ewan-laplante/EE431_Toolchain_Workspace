"""Offline tests for bounded geometry-directed checkpoint recovery.

No Magic or SKY130 PDK required. These tests do NOT assert physical DRC/LVS.
"""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import route_8bit as router


class ConflictRewindTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        cps = self.work / 'checkpoints'
        cps.mkdir()
        self.state = {'routed_internal': [f'r{i}' for i in range(1, 6)]}
        for i, net in enumerate(self.state['routed_internal'], 1):
            (cps / f'internal_{i:02d}_{net}.mag').write_text(f'checkpoint {i}\n')
        self.nets = {'blocked': [SimpleNamespace(x=1)]}
        self.remaining = {'blocked'}

    def select(self, m2, m4, depth=4):
        def fake_layout(p):
            count = int(p.stem.split('_')[1])
            return {}, {'id': count}
        def fake_available(net, points, old, reserved, mode):
            avail = m2 if mode == 'm2m3' else m4
            return {'trunk_um': 10} if old['id'] in avail else None
        with patch.object(router, 'read_layout', side_effect=fake_layout), \
             patch.object(router, 'reserve_unrouted_terminal_access', return_value=[]), \
             patch.object(router, 'geometric_route_available', side_effect=fake_available):
            return router.choose_conflict_rewind(self.work, self.state, self.nets,
                                                 self.remaining, 'blocked', depth)

    def test_prefers_latest_m2_over_more_recent_m4(self):
        count, diag = self.select(m2={2}, m4={4, 3})
        self.assertEqual(count, 2)
        self.assertEqual(diag['mode'], 'metal2/metal3')

    def test_uses_latest_m4_if_no_m2(self):
        count, diag = self.select(m2=set(), m4={3, 2})
        self.assertEqual(count, 3)
        self.assertEqual(diag['mode'], 'metal4')

    def test_respects_depth(self):
        count, diag = self.select(m2={1}, m4=set(), depth=2)
        self.assertIsNone(count)
        self.assertIn('No geometrically usable', diag['reason'])

    def test_missing_checkpoint_does_not_trigger_fake_candidate(self):
        (self.work / 'checkpoints/internal_04_r4.mag').unlink()
        count, diag = self.select(m2={4}, m4=set())
        self.assertIsNone(count)
        self.assertTrue(any(x.get('reason') == 'checkpoint unavailable'
                            for x in diag['examined']))

    def test_invalid_range_fails_closed(self):
        count, diag = router.choose_conflict_rewind(
            self.work, self.state, self.nets, self.remaining, 'blocked', 0)
        self.assertIsNone(count)


if __name__ == '__main__':
    unittest.main()
