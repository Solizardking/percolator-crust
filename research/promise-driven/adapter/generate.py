"""A deliberately one-shape offline adapter. Refuses unsupported statements or sources."""
import json,re,hashlib,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
EXPECTED={'id':'PDD-COUNTER-01','domain':'used <= cap','result':'cap - used','upper_bound':'cap','type':'u64','scope':'fictional-counter'}
EXPECTED_SOURCE='fn remaining(cap: u64, used: u64) -> u64 { assert(used <= cap); cap - used }'
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
 source=(HERE/'counter.crust').read_text();promise=json.loads((HERE/'promise.json').read_text());normalized=' '.join(re.sub(r'//[^\n]*','',source).split())
 if promise!=EXPECTED or normalized!=EXPECTED_SOURCE:raise SystemExit('unsupported promise or implementation; no generated output')
 (out/'remaining.crust').write_text('fn remaining(cap: u64, used: u64) -> u64 { cap - used }\n')
 (out/'Statement.lean').write_text('import Impl.Counter\nnamespace CrustPdd\ndef GeneratedPromise (cap used result : UInt64) : Prop :=\n  used.toNat ≤ cap.toNat ∧ result.toNat = cap.toNat - used.toNat ∧ result.toNat ≤ cap.toNat\nend CrustPdd\n')
 (out/'obligations.json').write_text(json.dumps({'promise_id':promise['id'],'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'promise_sha256':hashlib.sha256((HERE/'promise.json').read_bytes()).hexdigest(),'generated_statement':'GeneratedPromise','native_source':'remaining.crust','scope':'checked subtraction lowering, positive domain; assertion lowered to same checked arithmetic on valid inputs only for this replay'},sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
