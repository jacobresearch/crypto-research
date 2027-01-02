import json
def mk_env():
    S={}
    def src(i,url,pub,date,title): S[i]={"url":url,"publisher":pub,"date":date,"title":title}; return i
    def site(i,u,p): return src("site_"+i,u,p,"",f"{p} official site")
    def C(slug,name,group,hq,layers,summary,aim,products,swot,src_ids,ticker=None,lic=None,deals=None,adopt=None,aliases=None,models=None):
        d={"num":"","slug":slug,"name":name,"group":group,"hq":hq,"layers":layers,"models":models or [],"summary":summary,"aim":aim,
           "products":[{"name":a,"status":b,"what":c} for a,b,c in products],"licenses":[{"name":n,"src":s} for n,s in (lic or [])],
           "deals":[{"date":a,"kind":b,"text":c,"src":s} for a,b,c,s in (deals or [])],"adoption":[{"date":a,"metric":b,"value":c,"src":s} for a,b,c,s in (adopt or [])],
           "swot":{"s":swot[0],"w":swot[1],"o":swot[2],"t":swot[3]},"sources":src_ids,"updates":[]}
        if ticker: d["ticker"]=ticker
        if aliases: d["aliases"]=aliases
        return d
    return S,src,site,C
def finish(S,cs,market,path):
    used=set()
    for c in cs:
        ids=set(c["sources"])
        for k in ("licenses","deals","adoption"):
            for x in c[k]: ids|=set(x["src"])
        c["sources"]=sorted(ids); used|=ids
    for i,c in enumerate(cs): c["num"]=f"{i+1:02d}"
    miss=[i for i in used if i not in S]
    assert not miss, miss
    slugs=[c["slug"] for c in cs]; assert len(slugs)==len(set(slugs)), "dup slug"
    json.dump({"as_of":"2027-01-02","market":market,"companies":cs,"sources":{k:v for k,v in S.items() if k in used}},open(path,"w"),indent=1,ensure_ascii=False)
    print(path,len(cs))
