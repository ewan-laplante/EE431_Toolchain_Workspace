"""Saved local workspace configurations (no API keys or uploaded file contents)."""
import json, os, re
from pathlib import Path
from .circuit import CircuitError


def profile_dir():
    if os.environ.get('XDG_CONFIG_HOME'):
        path=Path(os.environ['XDG_CONFIG_HOME'])/'logicforge-studio'/'profiles'
    else:
        path=Path(__file__).resolve().parent.parent/'outputs'/'profiles'
    path.mkdir(parents=True,exist_ok=True)
    return path


def safe_id(name):
    if not isinstance(name,str) or not 1<=len(name.strip())<=65:
        raise CircuitError('Profile name must be 1..65 characters')
    name=re.sub('[^A-Za-z0-9_-]+','_',name.strip()).strip('_')
    if not name:raise CircuitError('Profile name must contain letters or numbers')
    return name


def save_profile(name, data):
    if not isinstance(data,dict):raise CircuitError('Profile configuration must be an object')
    obj=dict(data)
    for key in ('api_key','ai_key','ai_prompt','cells_zip','cv','reference_file'):
        obj.pop(key,None)
    if not isinstance(obj.get('config'),dict):raise CircuitError('Saved profile needs config object')
    encoded=json.dumps(obj,indent=2)
    if len(encoded)>262144:raise CircuitError('Profile exceeds size limit')
    path=profile_dir()/(safe_id(name)+'.json')
    path.write_text(encoded+'\n')
    return path.stem


def all_profiles():
    return [x.stem for x in sorted(profile_dir().glob('*.json'))]


def load_profile(name):
    path=profile_dir()/(safe_id(name)+'.json')
    if not path.is_file():raise CircuitError('Profile not found')
    return json.loads(path.read_text())
