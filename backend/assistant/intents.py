import re
from .entities import normalize

CAPABILITIES=['find_room','show_floor','normal_route','room_information','sensor_readings','occupancy',
              'risk','active_incidents','incident_location','exit_availability','emergency_route',
              'explain_route','assistance','start_session','end_session','capabilities']


def recognize(message):
    t=normalize(message)
    if re.search(r'\b(simulate|simulation scenario|close.*(?:exit|stair|corridor)|override|clearance|acknowledge|resolve.*incident|execute|shell|\bsql\b|python|ignore.*restrict|contact.*(?:rescue|services)|call\s*(?:911|112))\b',t):return 'unsupported'
    if re.search(r'\b(structurally safe|structural integrity|guaranteed safe|100% safe)\b',t):return 'capabilities'
    if re.search(r'\b(end|stop)\b.*\b(evacuation|session)\b',t):return 'end_session'
    if re.search(r'\b(start|create|begin)\b.*\b(persistent|evacuation session)\b',t):return 'start_session'
    if re.search(r'\b(assistance|rescue request|help (?:me )?walking)\b',t):return 'assistance'
    if re.search(r'\b(explain|why|reason)\b.*\b(route|exit|unavailable|changed|path)\b',t):return 'explain_route'
    if re.search(r'\b(evacuat\w*|emergency route|escape route)\b',t):return 'emergency_route'
    if re.search(r'\bexit\w*\b',t) and re.search(r'available|which|status|show|blocked',t):return 'exit_availability'
    if re.search(r'\b(show|where|focus|locate)\b.*\b(fire|incident|shaking|affected|earthquake)\b',t):return 'incident_location'
    if re.search(r'\b(incident|incidents|what happened|emergencies|alerts)\b',t):return 'active_incidents'
    if re.search(r'\b(risk|safe|safety status|danger)\b',t):return 'risk'
    if re.search(r'\b(occupancy|people|occupants|how crowded)\b',t):return 'occupancy'
    if re.search(r'\b(temperature|temp|smoke|vibration|acceleration|co2|co₂|air quality|sensors?|readings?)\b|how (?:hot|warm|cold)',t):return 'sensor_readings'
    if re.search(r'\b(take|navigate|directions|route|walk|go|travel|how (?:can|do) i get|get (?:me )?(?:from|to))\b',t):return 'normal_route'
    if re.search(r'\b(show|view|select|focus)\b.*\b(floor|level)\b',t):return 'show_floor'
    if re.search(r'\b(room information|room info|tell me about|capacity|details)\b',t):return 'room_information'
    if re.search(r'\b(find|locate|where|show)\b.*\b(?:room|classroom|\d{3})\b',t):return 'find_room'
    if re.search(r'\b(help|capabilities|what can|how (?:does|to use)|functionality|hello|hi)\b',t):return 'capabilities'
    return 'unknown'
