"""Resolve appointment status UIDs to display names using aprima_list_appointment_status."""

from __future__ import annotations

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.models.aprema.list_appointment_status import AprimaListAppointmentStatusModel


async def resolve_appointment_status_names(
    session: AsyncSession, status_uids: List[str]
) -> Dict[str, str]:
    """
    Resolve appointmentstatusuid to display name using aprima_list_appointment_status.
    Returns uid -> name (or uid if not found / table missing).
    """
    if not status_uids:
        return {}
    seen = list(dict.fromkeys(str(u) for u in status_uids if u is not None))
    try:
        stmt = select(
            AprimaListAppointmentStatusModel.appointmentstatusuid,
            AprimaListAppointmentStatusModel.name,
        ).where(AprimaListAppointmentStatusModel.appointmentstatusuid.in_(seen))
        result = await session.execute(stmt)
        rows = result.all()
    except ProgrammingError:
        return {}
    return {
        row.appointmentstatusuid: (row.name or row.appointmentstatusuid).strip() if row.name else row.appointmentstatusuid
        for row in rows
        if row.appointmentstatusuid is not None
    }
