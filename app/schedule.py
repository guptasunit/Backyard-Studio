"""Sequential timeline, phase table, and week-by-week cash flow (PRD 3.6)."""

from dataclasses import dataclass
from decimal import Decimal

from app.config import Config, Phase
from app.estimate import Estimate, Line
from app.money import ZERO, Range, allocate, round_half_up, total
from app.spec import DesignSpec
from app.types import PermitLevel, Timing


@dataclass(frozen=True)
class PhaseRow:
    phase_id: str
    name: str
    weeks: Range  # whole weeks, not money
    first_week: int
    lines: tuple[Line, ...]
    contingency: Range
    cost: Range  # lines + contingency
    cumulative: Range
    timings: tuple[Timing, ...]


@dataclass(frozen=True)
class Week:
    number: int
    phase_id: str
    amount: Range
    cumulative: Range


@dataclass(frozen=True)
class Schedule:
    phases: tuple[PhaseRow, ...]
    weeks: tuple[Week, ...]
    total_weeks: Range
    peak_week: Week | None  # largest likely outflow; earliest wins a tie


def _phase_weeks(phase: Phase, spec: DesignSpec, config: Config, level: PermitLevel) -> Range:
    if phase.duration is None:
        configured = config.permit_weeks[level]
        return Range(configured.low, configured.likely, configured.high)
    base, per = phase.duration.base, phase.duration.per_100_sqft
    scale = spec.footprint_sqft / Decimal(100)
    return Range(
        round_half_up(base.low + per.low * scale),
        round_half_up(base.likely + per.likely * scale),
        round_half_up(base.high + per.high * scale),
    )


@dataclass
class _Draft:
    phase: Phase
    weeks: Range
    own: list[tuple[Line, Range]]  # (line, its contingency share)
    carried: list[tuple[Line, Range, bool]]  # merged-in lines; True = pay in first week


def _contingency_shares(estimate: Estimate, phase_ids: list[str]) -> list[Range]:
    """Allocate contingency to phases pro rata, then to each phase's lines pro rata."""
    shares = [[0, 0, 0] for _ in estimate.lines]
    for column in range(3):
        by_phase = [
            [i for i, line in enumerate(estimate.lines) if line.phase == phase_id]
            for phase_id in phase_ids
        ]
        phase_costs = [sum(estimate.lines[i].amount[column] for i in idx) for idx in by_phase]
        phase_parts = allocate(estimate.contingency[column], phase_costs)
        for indexes, part in zip(by_phase, phase_parts, strict=True):
            line_parts = allocate(part, [estimate.lines[i].amount[column] for i in indexes])
            for i, line_part in zip(indexes, line_parts, strict=True):
                shares[i][column] = line_part
    return [Range(*share) for share in shares]


def _week_weights(timing: Timing, weeks: int, config: Config) -> list[int]:
    if timing is Timing.UPFRONT:
        return [1] + [0] * (weeks - 1)
    split = config.payment_split
    # Scaled by `weeks` so the evenly spread progress share stays an integer.
    weights = [split.progress] * weeks
    weights[0] += split.deposit * weeks
    weights[-1] += split.final * weeks
    return weights


def build_schedule(spec: DesignSpec, estimate: Estimate, config: Config) -> Schedule:
    project = config.projects[spec.project_type]
    level = estimate.permit_level
    no_permit = level is PermitLevel.NONE
    phases = [p for p in project.phases if not (no_permit and p.needs_permit)]

    stray = [x for x in estimate.lines if x.phase not in {p.id for p in phases} and any(x.amount)]
    if stray:
        raise ValueError(f"costs assigned to removed phases: {[x.item_id for x in stray]}")

    shares = _contingency_shares(estimate, [p.id for p in phases])
    drafts = []
    for phase in phases:
        own = [
            (line, share)
            for line, share in zip(estimate.lines, shares, strict=True)
            if line.phase == phase.id
        ]
        # A phase disappears when every one of its line items was dropped.
        emptied = not own and any(
            i.phase == phase.id and i.id in estimate.dropped for i in project.items
        )
        if not emptied:
            drafts.append(_Draft(phase, _phase_weeks(phase, spec, config, level), own, []))

    # Merge phases that round to zero weeks into the following phase's first week
    # (or, for a trailing phase, the previous phase's last week).
    kept: list[_Draft] = []
    pending: list[tuple[Line, Range, bool]] = []
    for draft in drafts:
        if draft.weeks.likely == 0:
            pending += [(line, share, True) for line, share in draft.own]
            continue
        draft.carried = pending
        draft.weeks = Range(max(draft.weeks.low, 1), draft.weeks.likely, max(draft.weeks.high, 1))
        pending = []
        kept.append(draft)
    if pending:
        if not kept:
            raise ValueError("every phase rounds to zero weeks; check phase durations")
        kept[-1].carried += [(line, share, False) for line, share, _ in pending]

    rows: list[PhaseRow] = []
    weeks: list[Week] = []
    spent = ZERO
    for draft in kept:
        length = draft.weeks.likely
        buckets = [[0, 0, 0] for _ in range(length)]
        entries = [(line, share, None) for line, share in draft.own] + list(draft.carried)
        for line, share, at_start in entries:
            if at_start is None:
                weights = _week_weights(line.timing, length, config)
            else:
                weights = [0] * length
                weights[0 if at_start else -1] = 1
            for column, amount in enumerate(line.amount.plus(share)):
                for bucket, part in zip(buckets, allocate(amount, weights), strict=True):
                    bucket[column] += part

        lines = tuple(line for line, _, _ in entries)
        contingency = total(share for _, share, _ in entries)
        cost = total(line.amount for line in lines).plus(contingency)
        first_week = len(weeks) + 1
        for bucket in buckets:
            amount = Range(*bucket)
            spent = spent.plus(amount)
            weeks.append(Week(len(weeks) + 1, draft.phase.id, amount, spent))
        rows.append(
            PhaseRow(
                phase_id=draft.phase.id,
                name=draft.phase.name,
                weeks=draft.weeks,
                first_week=first_week,
                lines=lines,
                contingency=contingency,
                cost=cost,
                cumulative=spent,
                timings=tuple(sorted({x.timing for x in lines}, key=list(Timing).index)),
            )
        )

    return Schedule(
        phases=tuple(rows),
        weeks=tuple(weeks),
        total_weeks=total(row.weeks for row in rows),
        peak_week=max(weeks, key=lambda w: w.amount.likely, default=None),
    )
