"""Synthetic event-time trip and activity teaching model; no device/network access."""
from dataclasses import dataclass, asdict
from math import isfinite
from pathlib import Path
import csv, json, random

@dataclass(frozen=True)
class Sample:
    event_id: str
    t: int
    speed: float | None
    fix_ok: bool
    ignition: bool | None
    engine: bool | None

@dataclass(frozen=True)
class Policy:
    start_kmh: float = 5
    stop_kmh: float = 2
    max_gap_s: int = 90
    split_stop_s: int = 300
    min_moving_s: int = 60
    def __post_init__(self):
        if not (isfinite(self.start_kmh) and isfinite(self.stop_kmh) and 0 <= self.stop_kmh < self.start_kmh and self.max_gap_s > 0 and self.split_stop_s > 0 and self.min_moving_s > 0):
            raise ValueError("invalid policy")

def normalize(samples):
    by_id = {}
    for p in samples:
        if type(p.t) is not int or p.t < 0 or not p.event_id or type(p.fix_ok) is not bool or any(x is not None and type(x) is not bool for x in (p.ignition,p.engine)):
            raise ValueError("invalid sample identity or field type")
        if p.event_id in by_id and p != by_id[p.event_id]:
            raise ValueError("conflicting event identity")
        by_id[p.event_id] = p
    data = sorted(by_id.values(),key=lambda x:x.t)
    if any(a.t == b.t for a,b in zip(data,data[1:])):
        raise ValueError("ambiguous timestamp; authoritative resolution needed")
    return data

def qualified_speed(p):
    return p.fix_ok and type(p.speed) in (float,int) and isfinite(p.speed) and p.speed >= 0

def intervals_and_ignition(samples, policy=Policy()):
    data = normalize(samples)
    intervals=[]; events=[]; motion="unknown"
    for a,b in zip(data,data[1:]):
        dt=b.t-a.t
        timely=dt<=policy.max_gap_s
        # Ignition edge evidence is independent of GPS fix quality.
        if timely and a.ignition is not None and b.ignition is not None and a.ignition != b.ignition:
            events.append(dict(observed_at=b.t,previous=a.ignition,current=b.ignition,earliest_after=a.t))
        if not timely or not qualified_speed(a) or not qualified_speed(b):
            motion="unknown"
        elif a.speed >= policy.start_kmh:
            motion="moving"
        elif a.speed <= policy.stop_kmh:
            motion="stationary"
        # Intermediate speed preserves only a contiguous known motion state.
        if motion=="moving":
            activity="moving"
        elif motion=="unknown":
            activity="unknown_motion"
        elif a.engine is None or b.engine is None:
            activity="stationary_engine_unknown"
        else:
            activity="idle" if a.engine else "stationary_engine_off"
        intervals.append(dict(start=a.t,end=b.t,seconds=dt,motion=motion,activity=activity,
                              reason="gap" if not timely else "invalid_fix_or_speed" if not qualified_speed(a) or not qualified_speed(b) else "qualified"))
    return intervals,events

def runs(intervals):
    result=[]
    for row in intervals:
        if result and result[-1]["motion"]==row["motion"] and result[-1]["end"]==row["start"]:
            result[-1]["end"]=row["end"];result[-1]["seconds"]+=row["seconds"]
        else:result.append({k:row[k] for k in ("start","end","seconds","motion")})
    return result

def trip_candidates(intervals, policy=Policy()):
    groups=runs(intervals); trips=[]; i=0
    while i<len(groups):
        g=groups[i]
        if g["motion"]!="moving":
            i+=1;continue
        start,end,moving=g["start"],g["end"],g["seconds"];bridged=0
        # Bridge only known stationary runs shorter than threshold, with later motion.
        while i+2<len(groups) and groups[i+1]["motion"]=="stationary" and groups[i+1]["seconds"]<policy.split_stop_s and groups[i+2]["motion"]=="moving":
            bridged+=groups[i+1]["seconds"];moving+=groups[i+2]["seconds"];end=groups[i+2]["end"];i+=2
        following=groups[i+1] if i+1<len(groups) else None
        reason="window_end" if following is None else "unknown_boundary" if following["motion"]=="unknown" else "confirmed_stop" if following["seconds"]>=policy.split_stop_s else "unconfirmed_tail_stop"
        trips.append(dict(start=start,end=end,elapsed_s=end-start,moving_s=moving,bridged_stop_s=bridged,qualified=moving>=policy.min_moving_s,end_reason=reason))
        i+=1
    return trips

def analyze(samples, policy=Policy()):
    data=normalize(samples); iv,events=intervals_and_ignition(data,policy)
    totals={k:0 for k in ("moving","idle","stationary_engine_off","stationary_engine_unknown","unknown_motion")}
    for r in iv:totals[r["activity"]]+=r["seconds"]
    window_s=data[-1].t-data[0].t if data else 0
    assert sum(totals.values())==window_s
    groups=runs(iv);stops=[dict(start=g["start"],end=g["end"],seconds=g["seconds"],confirmed=g["seconds"]>=policy.split_stop_s) for g in groups if g["motion"]=="stationary"]
    candidates=trip_candidates(iv,policy)
    return dict(window_s=window_s,unique_samples=len(data),totals=totals,intervals=iv,
                stops=stops,trip_candidates=candidates,ignition_events=events,
                moving_runs=sum(g["motion"]=="moving" for g in groups),
                qualifying_trips=sum(c["qualified"] for c in candidates))

def fixture():
    # Zero coordinates or device identifiers; timestamps are synthetic relative seconds.
    rows=[
    (0,0,False,False),(60,0,True,True),(120,25,True,True),(180,26,True,True),
    (240,0,True,True),(300,0,True,True),(360,30,True,True),(420,29,True,True),
    (480,0,False,False),(540,0,False,False),(600,0,False,False),(660,0,False,False),(720,0,False,False),
    (780,22,True,True),(840,21,True,True),(900,0,True,None),(960,0,True,None),
    (1020,24,True,True),(1080,26,True,True),(1140,0,True,True),(1200,0,True,True),
    (1260,0,True,True),(1320,0,True,True),(1380,0,True,True),(1440,0,True,True),
    (1620,28,True,True),(1680,29,True,True),(1740,0,False,False),(1800,0,False,False)]
    return [Sample("evt-"+str(i),t,s,True,ign,eng) for i,(t,s,ign,eng) in enumerate(rows)]

def save_csv(path,rows):
    if rows:
        with path.open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def experiment(out):
    source=fixture()
    result=analyze(source)
    deliveries=source+[source[3],source[11],source[22]]
    random.Random(8).shuffle(deliveries)
    equivalent=analyze(deliveries)==result
    assert equivalent
    summary={k:v for k,v in result.items() if k not in ("intervals","stops","trip_candidates","ignition_events")}
    summary.update(deliveries=len(deliveries),duplicates_removed=len(deliveries)-len(source),
                   replay_matches=equivalent,stationary_runs=len(result["stops"]),
                   confirmed_stops=sum(s["confirmed"] for s in result["stops"]),
                   ignition_edges=len(result["ignition_events"]),
                   naive_idle_s=result["totals"]["idle"]+sum(b.t-a.t for a,b in zip(source,source[1:]) if b.t-a.t>Policy().max_gap_s and qualified_speed(a) and a.speed<=Policy().stop_kmh and a.engine is True),
                   naive_policy="Illustrative left-hold comparator counts the entire 1440–1620 gap as idle; otherwise identical classification.",
                   limits="Synthetic batch reference; no physical trajectories, device/protocol, engine measurement, distributed or production validation.")
    out.mkdir(parents=True,exist_ok=True)
    save_csv(out/"samples.csv",[asdict(p) for p in source]);save_csv(out/"replayed-deliveries.csv",[asdict(p) for p in deliveries])
    for k in ("intervals","stops","trip_candidates","ignition_events"):save_csv(out/(k.replace("_","-")+".csv"),result[k])
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
    return result

if __name__=="__main__":
    experiment(Path(__file__).resolve().parent/"results")
