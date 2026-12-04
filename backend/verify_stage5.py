"""Reproducible isolated detection verification; no running server is reused."""
import asyncio
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from detection.service import DetectionService
from detection.storage import DetectionStorage
from sensors.simulator import SensorEngine
from navigation.building_graph import load_building_data


async def verify():
    report = {}
    with TemporaryDirectory(dir=Path(__file__).parent) as directory:
        for scenario in ('normal', 'fire', 'earthquake', 'sensor_failure', 'persistent_anomaly', 'environmental_anomaly'):
            engine = SensorEngine(load_building_data(), seed=42)
            service = DetectionService(engine.building, engine.sensors, DetectionStorage(Path(directory) / f'{scenario}.sqlite3'))
            await service.start()
            if scenario == 'fire':
                engine.set_scenario('fire', 'room-203', target_sensor_id='sensor-smoke-room-203')
                engine.scenario_started = (datetime.now(timezone.utc) - timedelta(seconds=40)).isoformat()
            elif scenario == 'sensor_failure':
                engine.set_scenario(scenario, sensor_id='sensor-smoke-room-203')
            elif scenario == 'earthquake':
                engine.set_scenario(scenario)
            counts = Counter()
            epoch = datetime.now(timezone.utc)
            for tick in range(180 if scenario == 'normal' else 12):
                readings = engine.step()
                # Accelerate computation, not the telemetry clock: preserve 1 Hz rates.
                clock = epoch + timedelta(seconds=tick)
                for reading in readings:
                    reading['timestamp'] = clock.isoformat()
                if scenario == 'persistent_anomaly':
                    for reading in readings:
                        if reading['roomId'] == 'room-203' and reading['type'] == 'air_quality':
                            reading['currentReading'] = 3500
                if scenario == 'environmental_anomaly':
                    for reading in readings:
                        if reading['roomId'] == 'room-203':
                            reading['currentReading'] = {'temperature':31,'smoke':11,'air_quality':2200}.get(reading['type'],reading['currentReading'])
                class Clock(datetime):
                    @classmethod
                    def now(cls, tz=None): return clock
                with patch('detection.preprocessing.datetime', Clock):
                    result = service._assess_sync(readings)
                counts.update(e.incident_type for e in result['events'])
                await service.incidents.apply(result['events'], {k: v['dataQuality'] for k, v in result['processed']['locations'].items()}, result['processed']['timestamp'])
            report[scenario] = {'eventObservations': dict(counts), 'newIncidents': dict(Counter(i.incident_type for i in service.incidents.list())), 'activeIncidents': dict(Counter(i.incident_type for i in service.incidents.list(active_only=True)))}
            await service.stop()
    print(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    asyncio.run(verify())
