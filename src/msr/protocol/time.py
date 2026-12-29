"""Discrete logical time. Wall-clock time is audit metadata only."""

from msr.contracts.base import StrictModel
from msr.protocol.errors import ProtocolError
from msr.protocol.units import require_time_unit


class LogicalTime(StrictModel):
    unit: str
    quantum: int
    instant: int

    def model_post_init(self, _context: object) -> None:
        require_time_unit(self.unit)
        if self.quantum <= 0:
            raise ProtocolError("logical quantum must be a positive integer")
        if self.instant < 0:
            raise ProtocolError("logical instant must be nonnegative")
        if self.instant % self.quantum != 0:
            raise ProtocolError("logical instant must align to the quantum")


def advance(time: LogicalTime, steps: int) -> LogicalTime:
    if steps < 0:
        raise ProtocolError("logical time cannot move backwards")
    return LogicalTime(
        unit=time.unit,
        quantum=time.quantum,
        instant=time.instant + (steps * time.quantum),
    )
