import json,sys
def peek(o,ind=0,maxlist=3,maxstr=300):
    sp=' '*ind
    if isinstance(o,dict):
        for k,v in o.items():
            if isinstance(v,(dict,list)):
                if isinstance(v,list) and (len(v)==0 or not isinstance(v[0],(dict,list))):
                    s=json.dumps(v)
                    print(f"{sp}{k}: {s[:maxstr]}{' ...(%d)'%len(v) if len(s)>maxstr else ''}")
                else:
                    print(f"{sp}{k}: ({type(v).__name__} len {len(v)})")
                    peek(v,ind+2,maxlist,maxstr)
            else:
                s=json.dumps(v)
                print(f"{sp}{k}: {s[:maxstr]}")
    elif isinstance(o,list):
        for i,v in enumerate(o[:maxlist]):
            if isinstance(v,(dict,list)):
                print(f"{sp}[{i}]")
                peek(v,ind+2,maxlist,maxstr)
            else:
                print(f"{sp}[{i}] {json.dumps(v)[:maxstr]}")
        if len(o)>maxlist: print(f"{sp}... ({len(o)} items)")
if __name__=="__main__":
    ml=int(sys.argv[2]) if len(sys.argv)>2 else 3
    peek(json.load(open(sys.argv[1])),maxlist=ml)
