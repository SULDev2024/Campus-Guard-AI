import re
from .models import ToolArguments

ORDINALS={'first':1,'ground':1,'second':2,'third':3,'fourth':4,'fifth':5,'sixth':6,'seventh':7,'eighth':8,'ninth':9,'tenth':10}

def normalize(message):return re.sub(r'\b(room|classroom|floor|level)(?=\d)',r'\1 ',message.lower().replace('’',"'"))


def extract(message, building, context):
    text=normalize(message)
    room_index={str(r['number']):r['id'] for f in building['floors'] for r in f['rooms']}
    numbers=re.findall(r'\b\d{3}\b',text)
    invalid=[n for n in numbers if n not in room_index]
    rooms=[room_index[n] for n in numbers if n in room_index]
    values={}
    if rooms: values['location_id']=rooms[-1]
    floor_match=re.search(r'\b(?:floor|level)\s*[-#]?\s*(\d+)\b',text) or re.search(r'\b(\d+)(?:st|nd|rd|th)\s+floor\b',text)
    level=int(floor_match.group(1)) if floor_match else next((v for k,v in ORDINALS.items() if re.search(r'\b'+k+r'\s+(?:floor|level)\b',text)),None)
    if level is not None:
        floor=next((f for f in building['floors'] if f['level']==level),None)
        if floor: values['floor_id']=floor['id']
        else: invalid.append(f'floor {level}')
    reference=context.get('referenced_room')
    if not rooms and re.search(r'\b(there|that room|this room)\b',text) and reference: values['location_id']=reference
    if 'from' in text:
        origin=re.search(r'\bfrom\s+(?:(?:room|classroom)\s*)?(\d{3}|there|here)\b',text)
        if origin:
            token=origin.group(1)
            values['source']=room_index.get(token) if token.isdigit() else reference if token=='there' else context.get('current_location')
    target=re.search(r'\b(?:to|towards?|destination)\s+(?:(?:room|classroom)\s*)?(\d{3}|there)\b',text)
    if target: values['destination']=room_index.get(target.group(1)) if target.group(1).isdigit() else reference
    if re.search(r"\b(?:i am|i'm|i’m|my (?:current )?location is)\s+(?:currently\s+)?(?:in|at)?\s*(?:room\s*)?\d{3}\b",text) and rooms:
        values['source']=rooms[0];values['_explicit_current']=rooms[0]
    if re.search(r'\b(?:step[- ]free|wheelchair|without (?:using )?stairs|no stairs|avoid (?:the )?stairs)\b',text):
        values.update(preference='step_free',profile='step_free')
    elif re.search(r'\blimited mobility\b',text): values['profile']='limited_mobility'
    elif re.search(r'\b(?:assistance required|need help walking)\b',text): values['profile']='assistance_required'
    elif re.search(r'\b(?:stairs only|use (?:the )?stairs|avoid (?:the )?elevator)\b',text): values['preference']='stairs'
    elif re.search(r'\b(?:elevator|lift)\b',text): values['preference']='elevator'
    for sensor,pattern in [('temperature',r'temperature|\btemp\b|how (?:hot|warm|cold)'),('smoke',r'smoke'),('vibration',r'vibration|acceleration'),('air_quality',r'co[₂2]|air quality|carbon dioxide'),('occupancy',r'occupancy|people|occupants')]:
        if re.search(pattern,text): values['sensor_type']=sensor;break
    for incident,pattern in [('potential_fire',r'fire'),('abnormal_shaking',r'earthquake|shaking'),('sensor_failure',r'sensor failure|offline sensor')]:
        if re.search(pattern,text):values['incident_type']=incident;break
    return {k:v for k,v in values.items() if v is not None},invalid


def arguments(values):
    return ToolArguments.model_validate({k:v for k,v in values.items() if k in ToolArguments.model_fields})
