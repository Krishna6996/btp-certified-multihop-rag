"""What distinguishes a question the certificate can never reach?

H3-deep found 115 bridge and 91 final questions with n1 = 0 across SEVENTY-FIVE
isolated passages: the certifier produced zero gold votes from 75 retrieved
passages. The paper is about where certificates cannot live, so those questions
need a characterization, not just a count.

Compares STARVED (n1=0 at k=75) against CERTIFIED (n1-n2>2f at k=75) on
quantities measured independently of the certifier:

  R            corpus occurrences of the gold answer (FTS5, 21M passages)
  r_judge@20   independent judge's count of supporting passages
  r_string@20  gold string present in title+text
  gold length  characters in the gold answer
  n_aliases    how many surface forms the gold answer has

Mann-Whitney for the counts. No API calls.
"""
import json, collections, math, statistics as st, sys
sys.path.insert(0,"src"); sys.path.insert(0,"experiments")
import h2_measure_r as h2ref
from btp.metrics.qa import is_abstention, normalize_answer
from btp.theory.runtime import offline_certified, ABSTAIN
matches=h2ref.matches; MISSING="\x00MISSING"
def label_of(a,g):
    if a is None: return MISSING
    return ABSTAIN if (is_abstention(a) or not a.strip()) else ("GOLD" if matches(a,g) else normalize_answer(a))
def mannwhitney(x,y):
    n1,n2=len(x),len(y); allv=sorted(x+y); rank={}; i=0
    while i<len(allv):
        j=i
        while j+1<len(allv) and allv[j+1]==allv[i]: j+=1
        for t in range(i,j+1): rank.setdefault(allv[i],(i+j)/2+1)
        i=j+1
    R1=sum(rank[v] for v in x); U=R1-n1*(n1+1)/2; mu=n1*n2/2
    ties=collections.Counter(allv); tc=sum(t**3-t for t in ties.values()); n=n1+n2
    sd=math.sqrt(n1*n2/12*((n+1)-tc/(n*(n-1)))) if n>1 else 0
    if sd==0: return 1.0
    z=(U-mu)/sd; return 2*(1-0.5*(1+math.erf(abs(z)/math.sqrt(2))))

A_deep={(d["key"],d["rank"]):d["answer"] for d in map(json.loads, open("runs/h3_deep/extract_ckpt.jsonl"))}
R={(r["qid"],r["hop"]):r["R_fts5_max"] for r in json.load(open("results/h2/oracle_R_fts5.json"))["rows"]}
summ={(r["qid"],r["hop"]):r for r in (json.loads(l) for l in open("runs/h2_judge_n300/summary_rows.jsonl"))}
rows=[json.loads(l) for l in open("runs/h2_judge_n300/rows.jsonl")]

K,F=75,1
groups=collections.defaultdict(list)
for r in rows:
    g=[normalize_answer(x) for x in r["gold"]]
    labs=[]
    for p in r["passages"][:K]:
        a=p["extract_answer"] if p["extract_answer"] is not None else A_deep.get((r["key"],p["rank"]))
        labs.append(label_of(a,g))
    labs=[x for x in labs if x is not MISSING]
    c=collections.Counter(x for x in labs if x is not ABSTAIN)
    n1=c.get("GOLD",0); n2=max((v for kk,v in c.items() if kk!="GOLD"),default=0)
    key=(r["qid"],r["hop"])
    grp = "CERTIFIED" if n1-n2>2*F else ("STARVED" if n1==0 else "PARTIAL")
    groups[grp].append({
        "key": key, "hop": r["hop"], "n1": n1, "n2": n2,
        "R": R[key], "r_judge": summ[key].get("r_judge@20") or 0,
        "r_string": summ[key]["r_string@20"],
        "gold_len": len(r["gold"][0]), "n_alias": len(r["gold"]),
    })

print(f"at k={K}, f={F}:  " + "  ".join(f"{g} {len(v)}" for g,v in sorted(groups.items())))
print()
S, C = groups["STARVED"], groups["CERTIFIED"]
print(f"{'quantity':<24} {'STARVED':>20} {'CERTIFIED':>20} {'p':>9}")
print("-"*78)
for f_ in ("R","r_judge","r_string","gold_len","n_alias"):
    a=[x[f_] for x in S]; b=[x[f_] for x in C]
    print(f"{f_:<24} med {st.median(a):>8.0f} mean {st.mean(a):>6.0f} "
          f"med {st.median(b):>6.0f} mean {st.mean(b):>6.0f} {mannwhitney(a,b):>9.4f}")
print()
zero_judge=sum(1 for x in S if x["r_judge"]==0)
zero_str  =sum(1 for x in S if x["r_string"]==0)
print(f"of {len(S)} STARVED queries:")
print(f"  {zero_judge} ({zero_judge/len(S):.0%}) had ZERO judged-supporting passages in the top 20")
print(f"  {zero_str} ({zero_str/len(S):.0%}) had ZERO gold string matches in the top 20")
print(f"  {sum(1 for x in S if x['R']<3)} had R < 3 (soundly corpus-limited)")
print(f"  {sum(1 for x in S if x['n2']>=3)} had a COMPETITOR with >=3 votes (confident wrong consensus)")
json.dump({"n":{k:len(v) for k,v in groups.items()},
           "starved_zero_judge":zero_judge,"starved_zero_string":zero_str},
          open("results/h2/who_is_starved.json","w"), indent=2)
print("\n-> results/h2/who_is_starved.json")
