"""Static contract checks for the executor heartbeat scheduler and per-job retry state."""
from pathlib import Path

source = (Path(__file__).resolve().parents[1] / 'heartbeat.luau').read_text(encoding='utf-8')
assert 'nextHeartbeatAt = 0' in source
assert 'now < state.nextNetworkAt or now < state.nextHeartbeatAt' in source
assert 'state.nextHeartbeatAt = completedAt + CONFIG.heartbeatInterval' in source
assert 'task.wait(math.min(CONFIG.heartbeatInterval, 1))' in source  # UI and teleport timeout loop stays responsive.
assert 'state.nextMove = os.clock() + CONFIG.retryBaseDelay' in source
assert 'state.nextMove = state.blacklist[jobId]' not in source
assert 'state.failedJob = ""' in source
print('PASS heartbeat source contract: interval gate, responsive local loop, per-job blacklist cooldown and failed-job reset')
