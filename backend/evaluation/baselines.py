"""Strong distance-optimal baselines, isolated from application APIs."""
import networkx as nx
from emergency.graph_policy import filtered_graph
from emergency.config import POLICY

def baseline(graph,building,source,associations,method,profile='standard',congestion=None):
    if method=='shortest':
        usable=nx.Graph();usable.add_nodes_from((n,d) for n,d in graph.nodes(data=True) if d.get('enabled',True) and not d.get('blocked'))
        for a,b,d in graph.edges(data=True):
            if a not in usable or b not in usable or d.get('blocked') or not d.get('enabled',True) or d['connection_type']=='elevator-transition':continue
            if profile in {'step_free','assistance_required'} and not d.get('accessibility',{}).get('step_free'):continue
            usable.add_edge(a,b,**d,cost=d['distance_m'])
        weight='cost'
    else: usable=filtered_graph(graph,associations,profile,POLICY,congestion);weight='emergency_cost'
    candidates=[]
    for exit in building['emergencyExits']:
        try:
            path=nx.shortest_path(usable,source,exit['id'],weight=weight)
            candidates.append((nx.path_weight(usable,path,weight),exit['id'],path))
        except (nx.NetworkXNoPath,nx.NodeNotFound):pass
    if not candidates:return None
    _,exit,path=min(candidates)
    distance=sum(graph.edges[a,b]['distance_m'] for a,b in zip(path,path[1:]))
    return dict(nodes=path,distance=distance,travel_seconds=sum(graph.edges[a,b]['distance_m']/(.72 if graph.edges[a,b]['connection_type']=='stair-transition' else 1.) for a,b in zip(path,path[1:])),exit=exit)

def validate_path(graph,path,associations,profile='standard',paused=False):
    """Independent policy oracle: deliberately does not call filtered_graph/router."""
    denied={frozenset((a['fromNodeId'],a['toNodeId'])) for a in associations if not a.get('available',True) or a.get('riskLevel') in {'high','critical'}}
    counts=dict(prohibited=0,accessibility=0,elevator=0,missing_edge=0,paused=int(bool(path) and paused))
    for a,b in zip(path or [],(path or [])[1:]):
        if not graph.has_edge(a,b):counts['missing_edge']+=1;continue
        d=graph.edges[a,b]
        counts['prohibited']+=int(frozenset((a,b)) in denied or d.get('blocked',False) or not d.get('enabled',True))
        counts['accessibility']+=int(profile in {'step_free','assistance_required'} and not d.get('accessibility',{}).get('step_free',False))
        counts['elevator']+=int(d['connection_type']=='elevator-transition')
    return counts

def eligible_exists(graph,building,source,associations,profile='standard',paused=False):
    if paused:return False
    usable=nx.Graph();usable.add_nodes_from(n for n,d in graph.nodes(data=True) if d.get('enabled',True) and not d.get('blocked'))
    for a,b in graph.edges:
        if a in usable and b in usable and not any(validate_path(graph,[a,b],associations,profile).values()):usable.add_edge(a,b)
    return any(source in usable and e['id'] in usable and nx.has_path(usable,source,e['id']) for e in building['emergencyExits'])
