from sentinel import *
out={}
for name,rec in read(ref/'distribution-return.json').items():
    if 'limits' not in rec or rec['group'] not in ('workflow','installed'):continue
    prefix='block' if rec['group']=='installed' else 'workflow'
    task,metric=name.split('-',1)
    def select(t,v,*_):
        if metric=='http':return t
        if metric=='throughput':return 6000/t
        return v['metrics']['timings_ms'][metric]
    blocks=[]
    for i in range(1,4):
        tag=prefix+str(i)
        assert valid_load(tag)
        rows=read(base/(tag+task+'.json'))
        assert len(rows)==45
        blocks.append([select(*r) for r in rows[5:]])
    stats=parity.summarize(blocks,rec['unit'])
    misses=[k for k,v in stats.items() if any(x<rec['limits'][k] if metric=='throughput' else x>rec['limits'][k] for x in v)]
    print(name,misses)
    out[name]=dict(observed=stats,limits=rec['limits'],outside=misses)
save('diagnostics.json',out)
