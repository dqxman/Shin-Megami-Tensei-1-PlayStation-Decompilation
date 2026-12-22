"""Regression checks for the SMT I English 1.1 and Japanese compiler sample."""
import unittest
from compiler_id import (DEFAULT, GP, load, analyze, original, link, probes, typed_source,
                          prepare, compile_candidates, compare, select, summary, validate, verify_leaf)

class TestProbes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prepare()
        cls.units={u:(typed_source(u,s),y,f) for u,s,y,f in probes()}
        cls.objects=compile_candidates(cls.units)
        cls.en,cls.scan=analyze(*load(DEFAULT,'en-v1.1'))
        cls.jp,cls.ref=analyze(*load(DEFAULT,'jp'))
        cls.rows=compare(cls.objects,cls.units,cls.en,cls.jp)

    def test_tags(self):
        self.assertEqual(self.scan['tags'],self.ref['tags'])
        self.assertEqual(len(self.scan['tags']),14)
        self.assertEqual({tag[-1] for tag in self.scan['tags']},{'47'})
        for info in (self.scan,self.ref):
            self.assertEqual(info['windows']['Main']['gp'],1120)
            self.assertEqual(sum(v['gp'] for k,v in info['windows'].items() if k!='Main'),0)

    def test_profiles(self):
        self.assertEqual(len(self.rows),177*18)
        self.assertFalse(any(r['result'].startswith('unresolved') for r in self.rows))
        for asm in ('2.77','2.81'):
            for opt,expected in ((1,38),(2,104),(3,88)):
                part=select(self.rows,opt,asm)
                validate(part,self.units)
                self.assertEqual(summary(part)['exact'],expected)
                self.assertTrue(all(r['jp_identical'] and (r['result']=='exact')==r['jp_exact'] for r in part))
        chosen=select(self.rows)
        self.assertEqual(summary(chosen)['bytes'],4180)
        prior={'read_e10','read_170','write_170','reset_508','read_184','clear_184','quantity'}
        self.assertTrue(prior<={r['function'] for r in chosen if r['result']=='exact'})

    def test_negative(self):
        # Change only an in-memory copy, in the GP offset of base_hp.
        blocks=dict(self.en)
        buf=bytearray(blocks[None])
        buf[0x4ab60-0x10000+16]^=1
        blocks[None]=buf
        altered=select(compare(self.objects,self.units,blocks,self.jp))
        self.assertEqual(summary(altered)['exact'],103)
        diff=[r for r in altered if not r['jp_identical']]
        self.assertEqual([r['function'] for r in diff],['base_hp'])
        self.assertTrue(diff[0]['jp_exact'])

    def test_relocations(self):
        obj=next(o for o in self.objects if (o['unit'],o['opt'],o['layout'],o['aspsxVersion'])==
                 ('compendium',2,'common','2.81'))
        _,syms,ranges=self.units['compendium']
        for name,symbol in [('base_hp','records'),('skill_flags','skills'),('exchange_group','exchange')]:
            fn=next(f for f in obj['functions'] if f['name']==name)
            spec=ranges[name]
            self.assertEqual(link(obj,fn,spec[0],syms),original(self.en,spec))
            changed=dict(syms)
            changed[symbol]+=4
            self.assertNotEqual(link(obj,fn,spec[0],changed),original(self.en,spec))
            del changed[symbol]
            with self.assertRaises(KeyError): link(obj,fn,spec[0],changed)

    def test_leaf(self):
        self.assertEqual(verify_leaf(self.objects,self.units,self.en),71509)

if __name__=='__main__': unittest.main(verbosity=2)
