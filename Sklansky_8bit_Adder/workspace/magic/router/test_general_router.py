"""Regression checks for terminal access, routing priority, and reversible replay.

Run: python3 -m unittest magic/router/test_general_router.py -v
These tests do not claim physical DRC/LVS; that requires Docker SKY130 Magic.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from route_8bit import (reserve_unrouted_terminal_access,
                        reserved_terminal_collision,route_order,rewind_internal)


def terminal(name,inst,pin,x,y):
    return SimpleNamespace(net=name,inst=inst,pin=pin,x=x,y=y)


class GeneralRouterTests(unittest.TestCase):
    def test_guard_blocks_wire_crossing_future_terminal(self):
        nets={'G6':[terminal('G6','G6','Y',1000,2000)],
              'P5_4':[terminal('P5_4','P5_4','Y',160480,53100)]}
        guard=reserve_unrouted_terminal_access(nets,{'G6','P5_4'},[], 'G6',False)
        old_g6_wire={'metal2': [(142998,53090,177480,53110)]}
        self.assertEqual(reserved_terminal_collision(old_g6_wire,guard)['net'],'P5_4')
        self.assertIsNone(reserved_terminal_collision({'metal2':[(142998,53690,177480,53710)]},guard))

    def test_excludes_current_and_completed_net(self):
        nets={'a':[terminal('a','U_a','Y',100,200)],
              'b':[terminal('b','U_b','Y',400,200)],
              'c':[terminal('c','U_c','Y',600,200)]}
        x=reserve_unrouted_terminal_access(nets,set(nets),['a'],'b',False)
        self.assertEqual([item[0] for item in x],['c'])

    def test_promoted_net_goes_first(self):
        # Use synthetic points with net-name subset.
        nets={n:[terminal(n,n,'Y',x,0),terminal(n,n,'A',x+100,0)]
              for x,n in enumerate(['G3_0','G5_4','P6'])}
        state={'routed_internal':['G5_4'],'priority_nets':['P6']}
        self.assertEqual(route_order(nets,set(nets),state),['P6','G3_0'])

    def test_rewind_archives_original_and_trims_stale_checkpoints(self):
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)
            (work/'checkpoints').mkdir()
            (work/'Sklansky_8bit_Combined.mag').write_text('LIVE')
            for n,name in enumerate(['alpha','beta','gamma'],1):
                (work/'checkpoints'/f'internal_{n:02d}_{name}.mag').write_text('CP'+str(n))
            state={'routed_internal':['alpha','beta','gamma'],
                   'routed_io':[],'power_linked':False,'power_taps':[],
                   'attempts':{'signal:alpha':{},'signal:beta':{},'signal:gamma':{}},
                   'status':'STOPPED_NO_VERIFIED_ROUTE','failed':{'name':'delta'}}
            # Mock only Magic's environmental audit; test the isolation logic.
            with mock.patch('route_8bit.audit_state',return_value=(True,{'drc':0})):
                rewind_internal(work,state,[],set(),None,30,2,priority='delta')
            self.assertEqual((work/'Sklansky_8bit_Combined.mag').read_text(),'CP2')
            self.assertEqual(state['routed_internal'],['alpha','beta'])
            self.assertEqual(state['priority_nets'],['delta'])
            self.assertIsNone(state['failed'])
            self.assertNotIn('signal:gamma',state['attempts'])
            folder=work/'recovery_archives'/'rewind_01'
            self.assertEqual((folder/'Sklansky_8bit_Combined.mag').read_text(),'LIVE')
            self.assertTrue((folder/'removed_checkpoints'/'internal_03_gamma.mag').exists())
            self.assertFalse((work/'checkpoints'/'internal_03_gamma.mag').exists())
            self.assertEqual(json.loads((work/'routing_progress.json').read_text())['routed_internal'],['alpha','beta'])


if __name__=='__main__':unittest.main()
