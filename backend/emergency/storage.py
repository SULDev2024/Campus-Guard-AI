from __future__ import annotations

import json
import sqlite3
from datetime import datetime,timezone
from contextlib import contextmanager
from pathlib import Path
from typing import Any


class EmergencyStorage:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path)
        try:
            yield db
            db.commit()
        finally:
            db.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS emergency_sessions(id TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS emergency_routes(id INTEGER PRIMARY KEY, session_id TEXT NOT NULL, version INTEGER NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS emergency_assistance(id TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS emergency_overrides(id TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS emergency_override_history(id INTEGER PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS control_events(id INTEGER PRIMARY KEY,category TEXT NOT NULL,reference TEXT NOT NULL,action TEXT NOT NULL,timestamp TEXT NOT NULL,payload TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_control_events_time ON control_events(timestamp);
            """)

    def save_session(self, session: dict[str, Any]):
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO emergency_sessions VALUES(?,?,?)", (session["sessionId"], json.dumps(session), session["updatedAt"]))
            route = session.get("route")
            if session['status'] == 'ended':
                return
            db.execute("INSERT INTO emergency_routes(session_id,version,payload,created_at) VALUES(?,?,?,?)", (session["sessionId"], session["routeVersion"], json.dumps({'route': route, 'status': session.get('routeStatus'), 'initialCalculation':session['routeVersion']==1,'invalidationReason': session.get('invalidatedReason')}), session["updatedAt"]))
            db.execute("DELETE FROM emergency_routes WHERE id NOT IN (SELECT id FROM emergency_routes ORDER BY id DESC LIMIT 500)")
            self._event(db,'route',session['sessionId'],'route_invalidated' if session.get('invalidatedReason') else 'route_calculated',session['updatedAt'],{'version':session['routeVersion'],'locationId':session['currentLocationId'],'exitId':(route or {}).get('destinationId'),'status':session.get('routeStatus'),'reason':session.get('invalidatedReason')})
            if session.get('invalidatedReason') and route:
                self._event(db,'route',session['sessionId'],'alternative_route_selected',session['updatedAt'],{'version':session['routeVersion'],'exitId':route['destinationId'],'locationId':session['currentLocationId']})

    def load_sessions(self):
        with self._db() as db:
            db.row_factory = sqlite3.Row
            return [json.loads(row[0]) for row in db.execute("SELECT payload FROM emergency_sessions ORDER BY updated_at DESC LIMIT 100")]

    def load_active_sessions(self):
        # Active state must not disappear behind the bounded historical list.
        with self._db() as db:
            return [json.loads(row[0]) for row in db.execute("SELECT payload FROM emergency_sessions WHERE json_extract(payload,'$.status')='active' ORDER BY updated_at DESC")]

    def list_assistance(self):
        with self._db() as db:
            db.row_factory = sqlite3.Row
            return [json.loads(row[0]) for row in db.execute("SELECT payload FROM emergency_assistance ORDER BY updated_at DESC LIMIT 100")]

    def save_assistance(self, item: dict[str, Any]):
        with self._db() as db:
            previous=db.execute('SELECT payload FROM emergency_assistance WHERE id=?',(item['requestId'],)).fetchone()
            if not previous or json.loads(previous[0])['status'] != item['status']:
                self._event(db,'assistance',item['requestId'],item['status'],item['updatedAt'],item)
            db.execute("INSERT OR REPLACE INTO emergency_assistance VALUES(?,?,?)", (item["requestId"], json.dumps(item), item["updatedAt"]))

    def list_overrides(self):
        with self._db() as db:
            db.row_factory = sqlite3.Row
            return [json.loads(row[0]) for row in db.execute("SELECT payload FROM emergency_overrides")]

    def save_override(self, item: dict[str, Any]):
        with self._db() as db:
            # Keep one current input per element/type; repeated controls replace,
            # rather than accumulating contradictory active overrides.
            rows = db.execute('SELECT id,payload FROM emergency_overrides').fetchall()
            for row_id, payload in rows:
                previous = json.loads(payload)
                if (previous.get('elementId'), previous.get('overrideType')) == (item.get('elementId'), item.get('overrideType')):
                    db.execute('DELETE FROM emergency_overrides WHERE id=?', (row_id,))
            db.execute("INSERT OR REPLACE INTO emergency_overrides VALUES(?,?,?)", (item["overrideId"], json.dumps(item), item["updatedAt"]))
            db.execute('INSERT INTO emergency_override_history(payload,created_at) VALUES(?,?)', (json.dumps(item), item['updatedAt']))
            self._event(db,'override',item['elementId'],'simulation_override',item['updatedAt'],item)
            db.execute('DELETE FROM emergency_override_history WHERE id NOT IN (SELECT id FROM emergency_override_history ORDER BY id DESC LIMIT 500)')

    def clear_overrides(self):
        with self._db() as db:
            self._event(db,'override','building','simulation_overrides_reset',datetime.now(timezone.utc).isoformat(),{'administratorControlled':True})
            db.execute("INSERT INTO emergency_override_history(payload,created_at) VALUES(?,datetime('now'))", (json.dumps({'action':'reset','administratorControlled':True}),))
            db.execute("DELETE FROM emergency_overrides")

    @staticmethod
    def _event(db,category,reference,action,timestamp,payload):
        db.execute('INSERT INTO control_events(category,reference,action,timestamp,payload) VALUES(?,?,?,?,?)',(category,reference,action,timestamp,json.dumps(payload)))
        db.execute('DELETE FROM control_events WHERE id NOT IN (SELECT id FROM control_events ORDER BY id DESC LIMIT 5000)')
