"""Read/validate the 2D frame selection and decide safely before reference selection."""
import csv, hashlib, re
from pathlib import Path

def load_manifest(path):
 path=Path(path); raw=path.read_bytes(); text=raw.decode('utf-8-sig').splitlines();reader=csv.DictReader(text);required={'date_dir','frame_id','status_2d'}
 if not reader.fieldnames or not required.issubset(reader.fieldnames):raise ValueError('Invalid 2D QA manifest columns')
 entries={}
 for row in reader:
  date=row['date_dir'].strip();ident=row['frame_id'].strip();status=row['status_2d'].strip();key=(date,ident)
  if not re.fullmatch(r'\d{8}',date) or not re.fullmatch(r'\d{8}',ident) or status not in ('accepted','reject_any_roi'):raise ValueError('Malformed 2D QA entry: '+repr(row))
  if key in entries:raise ValueError('Duplicate 2D QA entry: '+repr(key))
  entries[key]=status
 if not entries:raise ValueError('Empty 2D QA manifest')
 return entries,hashlib.sha256(raw).hexdigest()

def filter_comparisons(date,comparisons,entries):
 accepted=[];decisions=[]
 for ident,header in comparisons:
  status=entries.get((date,ident),'not_in_2d_results')
  decisions.append({'frame_id':ident,'status_2d':status,'mjd':header.get('mjd'),'used':status=='accepted'})
  if status=='accepted':accepted.append((ident,header))
 return accepted,decisions
