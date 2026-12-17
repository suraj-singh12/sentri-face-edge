from sentinel import *
out=read(base/'diagnostics.json')
name='warm-signin-paint'
stats=parity.summarize([[read(base/f'paint{i}-{j}.json')['ms'] for j in range(5,45)] for i in range(1,4)],'ms')
limits=read(ref/'controls.json')[name]['limits']
out[name]=dict(observed=stats,limits=limits,outside=[k for k,v in stats.items() if max(v)>limits[k]])
for i in range(1,4):
    tag=f'paint{i}'
    assert valid_load(tag)
    def deps(folder):return sorted((r['module'],r['sha256']) for r in read(folder/(tag+'env.json'))['loaded'] if r['module'].lower()!='sentrifaceedge.exe')
    assert deps(base)==deps(ref)
for name,rec in out.items():
    assert rec['limits']==read(ref/'controls.json')[name]['limits']
    rec['sentinel_blocked']=name in ('find-http','resume-http')
    print(name,rec['outside'],rec['observed'],rec['limits'])
save('timings.json',out)
