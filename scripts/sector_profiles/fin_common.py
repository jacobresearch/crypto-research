import sys,re; sys.path.insert(0, __import__("os").path.dirname(__file__))
from common import mk_env, finish
def build(rows,G,L,market_fn,extra,out,srcs):
    S,src,site,C=mk_env()
    for s in srcs: src(*s)
    cs=[]
    for line in rows.strip().split("\n"):
        slug,name,g,t,hq,url,summ,aim,prod,s,w,o,th=line.split("|")
        sid=site(slug,url,re.sub(r"\s*\(.*\)","",name))
        c=C(slug,name,G[g],hq or "Global",[L[g]],summ,aim,[(prod,"Live",name)],([s],[w],[o],[th]),[sid]+extra.get(slug,[]),ticker=t or None,aliases=[name])
        c["products"]=[{"name":prod,"status":"Live","what":aim}]
        cs.append(c)
    finish(S,cs,market_fn(S),out)
