"""Require every exact-source browser case once across successful CI shards."""
import argparse
import json
from pathlib import Path


def _require(condition,message):
    if not condition:raise ValueError(message)


def validate_coverage(root,source,total=2):
    root=Path(root);expected={root/endpoint/browser/f'shard-{index}.json'
        for endpoint in ('minimum','current') for browser in ('chromium','webkit') for index in range(total)}
    _require(set(root.glob('*/*/shard-*.json'))==expected,'Missing or unexpected browser shard receipts')
    summary={}
    for endpoint in ('minimum','current'):
        for browser in ('chromium','webkit'):
            inventory=None;seen=set();sizes=[]
            for index in range(total):
                path=root/endpoint/browser/f'shard-{index}.json'
                packet=json.loads(path.read_text(encoding='utf-8'))
                _require(isinstance(packet,dict),f'{path}: receipt must be an object')
                _require(packet.get('source')==source,f'{path}: wrong source')
                _require(packet.get('endpoint')==endpoint and packet.get('browser')==browser,f'{path}: wrong lane')
                _require(type(packet.get('shard_index')) is int and packet['shard_index']==index
                         and type(packet.get('shard_total')) is int and packet['shard_total']==total,f'{path}: wrong shard identity')
                _require(packet.get('complete') is True and type(packet.get('exitstatus')) is int
                         and packet['exitstatus']==0,f'{path}: incomplete or failed invocation')
                for key in ('all_ids','selected_ids','passed_ids'):
                    values=packet.get(key)
                    _require(isinstance(values,list) and values and all(isinstance(v,str) and v for v in values)
                             and values==sorted(set(values)),f'{path}: invalid {key}')
                all_ids=set(packet['all_ids']);selected=set(packet['selected_ids'])
                _require(packet['passed_ids']==packet['selected_ids'],f'{path}: missing/skipped/extra execution')
                _require(selected<=all_ids and not selected&seen,f'{path}: duplicate or foreign cases')
                if inventory is None:inventory=all_ids
                _require(inventory==all_ids,f'{path}: different source inventories')
                seen.update(selected);sizes.append(len(selected))
            _require(seen==inventory,f'{endpoint}/{browser}: incomplete case coverage')
            _require(max(sizes)-min(sizes)<=1,f'{endpoint}/{browser}: unbalanced shard counts')
            summary[endpoint+'/'+browser]=dict(cases=len(seen),shard_cases=sizes)
    return dict(source=source,lanes=summary)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('build/browser-coverage'))
    parser.add_argument('--source',required=True)
    args=parser.parse_args()
    try:summary=validate_coverage(args.root,args.source)
    except (ValueError,OSError) as error:parser.exit(1,'FAIL browser coverage: '+str(error)+'\n')
    (args.root/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print('PASS exact-source browser coverage:',json.dumps(summary))


if __name__=='__main__':main()
