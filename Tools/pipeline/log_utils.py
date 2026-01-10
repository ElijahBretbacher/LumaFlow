
from __future__ import annotations

# Tools/pipeline/log_utils.py
from dataclasses import dataclass, asdict, is_dataclass
from pathlib import Path
from typing import List, Literal, Any
from datetime import datetime
from .config import LOG_PATH_ABSOLUTE
import json

# --- Data models ----------------------------------------------------------

@dataclass
class LogRename:
    old: str
    new: str

@dataclass
class LogRenameRun:
    id: datetime
    kind: Literal["rename"]
    folder: str
    created_at: str
    operations: List[LogRename]


@dataclass
class LogPack:
    base_name: str      # e.g. "Rock"
    output_file: str    # e.g. "Rock_ORM.png"
    ao: str | None      # source filenames
    rough: str | None
    metal: str | None


@dataclass
class LogPackRun:
    id: datetime
    kind: Literal["pack"]
    folder: str
    created_at: str
    operations: List[LogPack]
    
@dataclass
class LogMessage:
    id: datetime
    kind: Literal["message"]
    message: str
    
    
# ------------ Functions ----------------------------

# write to log with structured format
def write_log_specific(logobj: Any):
    if not is_dataclass(logobj):
        raise TypeError(f"expected a dataclass instance, got {type(logobj)!r}")
    data = asdict(logobj) # type: ignore --> we check for it above...
    
    with Path(LOG_PATH_ABSOLUTE).open(mode="w") as f: 
        json.dump(data, f, indent=2)
        
# write to log with object built from simple string
def write_log(message_str: str):
    logmsg= LogMessage(id=datetime.now(),kind="message", message=message_str)
    write_log_specific(logmsg)
    
# read from log. still in production
def read_log(folder: str|Path):
    folder_path = Path(folder)
    for f in folder_path.iterdir():
        if f.name.endswith(LOG_PATH_ABSOLUTE):
            print("[LOG]: Logfile found. Reading contents...")
            log = open(f)
            logdata = json.loads(log.read())
            print(logdata)
            return logdata
        